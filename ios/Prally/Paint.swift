import CoreGraphics
import ImageIO
import MetalKit

/// Draws what the game asks for, in the order it asks. The game decides everything that is in the picture; this class
/// only loads the models and pictures once and then follows the list. web/index.html and Paint.java do the same.
final class Paint {
    static let samples = 4
    static let colours: MTLPixelFormat = .bgra8Unorm
    static let depths: MTLPixelFormat = .depth32Float
    /// How many pictures may be on their way to the screen at once. Each has its own lists.
    static let inFlight = 3

    /// Pictures, and the texture slot each one keeps for good. The last three are read as they are: two are already in screen
    /// colours, and the third holds numbers.
    private static let pictures = ["grass", "meadow", "dirt", "rough", "rock", "props", "cars", "leaves", "sprites", "badge", "waves"]
    private static let waves = 10, map = 11, shade = 12, light = 13
    private static let shadeDots = 2048, mapWide = 1040, mapHigh = 832
    /// Looks, in the order of shaders/build.py.
    private static let names = ["depth", "depthleaf", "ground", "props", "rock", "car", "leaf", "water", "sprite", "glass"]
    private static let ground = 2, props = 3, leaf = 6, water = 7, sprite = 8, glass = 9
    private static let mostCorners = 125_000, mostOrder = 640_000, mostBatches = 400, mostThings = 3_000, mostLoose = 60_000

    private struct Lists { let light, things, loose: MTLBuffer }

    private let game: UInt64
    private let looks: [MTLRenderPipelineState]
    private let solidDepth, glowDepth, glassDepth: MTLDepthStencilState
    private let textures: [MTLTexture]
    private let samplers: [MTLSamplerState]
    private let land, landOrder, models, modelOrder: MTLBuffer
    private let lists: [Lists]
    private var batches = [prally_Batch](repeating: prally_Batch(), count: Paint.mostBatches)

    init?(on device: MTLDevice, queue: MTLCommandQueue, game: UInt64) {
        guard let library = device.makeDefaultLibrary(), let work = queue.makeCommandBuffer(), let copier = work.makeBlitCommandEncoder() else { return nil }
        self.game = game

        var looks: [MTLRenderPipelineState] = []
        for (i, name) in Paint.names.enumerated() {
            guard let look = Paint.look(i, name, library, device) else { return nil }
            looks.append(look)
        }
        self.looks = looks

        func depth(_ test: MTLCompareFunction, _ write: Bool) -> MTLDepthStencilState? {
            let plan = MTLDepthStencilDescriptor()
            plan.depthCompareFunction = test
            plan.isDepthWriteEnabled = write
            return device.makeDepthStencilState(descriptor: plan)
        }
        guard let solidDepth = depth(.less, true), let glowDepth = depth(.less, false), let glassDepth = depth(.always, false) else { return nil }
        self.solidDepth = solidDepth
        self.glowDepth = glowDepth
        self.glassDepth = glassDepth

        // The ground: made once by the game, then it stays.
        let shared = MTLResourceOptions.storageModeShared
        guard let land = device.makeBuffer(length: Paint.mostCorners * MemoryLayout<prally_Corner>.stride, options: shared),
              let landOrder = device.makeBuffer(length: Paint.mostOrder * 4, options: shared) else { return nil }
        var dots = [UInt8](repeating: 0, count: Paint.mapWide * Paint.mapHigh * 4)
        _ = prally_ground(game, land.contents().assumingMemoryBound(to: prally_Corner.self), Paint.mostCorners,
                          landOrder.contents().assumingMemoryBound(to: UInt32.self), Paint.mostOrder, &dots, dots.count)
        self.land = land
        self.landOrder = landOrder

        guard let file = Bundle.main.url(forResource: "models", withExtension: "bin"), let bytes = try? Data(contentsOf: file) else { return nil }
        let many = bytes.withUnsafeBytes { Int($0.load(as: UInt32.self)) }, links = bytes.withUnsafeBytes { Int($0.load(fromByteOffset: 4, as: UInt32.self)) }
        let split = 8 + many * MemoryLayout<prally_Corner>.stride
        guard bytes.count >= split + links * 4,
              let models = bytes.withUnsafeBytes({ all in all.baseAddress.flatMap { device.makeBuffer(bytes: $0 + 8, length: split - 8, options: shared) } }),
              let modelOrder = bytes.withUnsafeBytes({ all in all.baseAddress.flatMap { device.makeBuffer(bytes: $0 + split, length: links * 4, options: shared) } }) else { return nil }
        self.models = models
        self.modelOrder = modelOrder

        var textures: [MTLTexture] = []
        for (slot, name) in Paint.pictures.enumerated() {
            guard let texture = Paint.picture(name, slot < 8 ? .rgba8Unorm_srgb : .rgba8Unorm, device) else { return nil }
            copier.generateMipmaps(for: texture)
            textures.append(texture)
        }
        copier.endEncoding()
        work.commit()
        let mapPlan = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: Paint.mapWide, height: Paint.mapHigh, mipmapped: false)
        let shadePlan = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: Paint.depths, width: Paint.shadeDots, height: Paint.shadeDots, mipmapped: false)
        shadePlan.usage = [.renderTarget, .shaderRead]
        shadePlan.storageMode = .private
        guard let map = device.makeTexture(descriptor: mapPlan), let shade = device.makeTexture(descriptor: shadePlan) else { return nil }
        map.replace(region: MTLRegionMake2D(0, 0, Paint.mapWide, Paint.mapHigh), mipmapLevel: 0, withBytes: dots, bytesPerRow: Paint.mapWide * 4)
        self.textures = textures + [map, shade]

        var samplers: [MTLSamplerState] = []
        for slot in 0...Paint.shade {
            let plan = MTLSamplerDescriptor()
            plan.minFilter = .linear
            plan.magFilter = .linear
            plan.mipFilter = slot < Paint.map ? .linear : .notMipmapped
            let again = slot < 5 || slot == Paint.waves
            plan.sAddressMode = again ? .repeat : .clampToEdge
            plan.tAddressMode = again ? .repeat : .clampToEdge
            if slot < 7 { plan.maxAnisotropy = 4 }
            if slot == Paint.shade { plan.compareFunction = .lessEqual }
            guard let sampler = device.makeSamplerState(descriptor: plan) else { return nil }
            samplers.append(sampler)
        }
        self.samplers = samplers

        lists = (0..<Paint.inFlight).compactMap { _ in
            guard let light = device.makeBuffer(length: 256, options: shared),
                  let things = device.makeBuffer(length: Paint.mostThings * MemoryLayout<prally_Thing>.stride, options: shared),
                  let loose = device.makeBuffer(length: Paint.mostLoose * MemoryLayout<prally_Loose>.stride, options: shared) else { return nil }
            return Lists(light: light, things: things, loose: loose)
        }
        if lists.count != Paint.inFlight { return nil }
    }

    /// Draws the picture `prally_frame` set up. `turn` picks lists the graphics chip is no longer reading.
    func draw(with commands: MTLCommandBuffer, onto screen: MTLRenderPassDescriptor, turn: Int) {
        let now = lists[turn]
        var counts: [UInt32] = [0, 0, 0]
        prally_lists(game, now.light.contents().assumingMemoryBound(to: Float.self), 64, &batches, batches.count,
                     now.things.contents().assumingMemoryBound(to: prally_Thing.self), Paint.mostThings,
                     now.loose.contents().assumingMemoryBound(to: prally_Loose.self), Paint.mostLoose, &counts, 3)
        let orders = batches[0..<Int(counts[0])]

        // First the picture the sun sees: how far everything is from it.
        let dark = MTLRenderPassDescriptor()
        dark.depthAttachment.texture = textures[Paint.shade]
        dark.depthAttachment.loadAction = .clear
        dark.depthAttachment.storeAction = .store
        dark.depthAttachment.clearDepth = 1
        if let brush = commands.makeRenderCommandEncoder(descriptor: dark) {
            brush.setDepthBias(4, slopeScale: 1.6, clamp: 0.02)
            brush.setFragmentTexture(textures[7], index: 7)
            brush.setFragmentSamplerState(samplers[7], index: 7)
            follow(orders.filter { $0.pass == 0 }, now, brush)
            brush.endEncoding()
        }
        if let brush = commands.makeRenderCommandEncoder(descriptor: screen) {
            brush.setFragmentTextures(textures, range: 0..<textures.count)
            brush.setFragmentSamplerStates(samplers, range: 0..<samplers.count)
            brush.setFragmentBuffer(now.light, offset: 0, index: Paint.light)
            follow(orders.filter { $0.pass == 1 }, now, brush)
            brush.endEncoding()
        }
    }

    private func follow(_ orders: [prally_Batch], _ now: Lists, _ brush: MTLRenderCommandEncoder) {
        brush.setFrontFacing(.counterClockwise)
        brush.setVertexBuffer(now.light, offset: 0, index: Paint.light)
        var last = -1
        for order in orders {
            let look = Int(order.look), first = Int(order.first), count = Int(order.count)
            if look != last {
                last = look
                brush.setRenderPipelineState(looks[look])
                brush.setCullMode(look >= Paint.props && look < Paint.leaf ? .back : .none)
                brush.setDepthStencilState(look == Paint.glass ? glassDepth : look == Paint.sprite || look == Paint.water ? glowDepth : solidDepth)
                let flat = look == Paint.ground || look == Paint.water
                brush.setVertexBuffer(flat ? land : look >= Paint.sprite ? now.loose : models, offset: 0, index: 0)
                if !flat && look < Paint.sprite { brush.setVertexBuffer(now.things, offset: 0, index: 1) }
            }
            if look >= Paint.sprite {
                brush.drawPrimitives(type: .triangle, vertexStart: first, vertexCount: count)
            } else if look == Paint.ground || look == Paint.water {
                brush.drawIndexedPrimitives(type: .triangle, indexCount: count, indexType: .uint32, indexBuffer: landOrder, indexBufferOffset: first * 4)
            } else {
                brush.setVertexBufferOffset(Int(order.from) * MemoryLayout<prally_Thing>.stride, index: 1)
                brush.drawIndexedPrimitives(type: .triangle, indexCount: count, indexType: .uint32, indexBuffer: modelOrder, indexBufferOffset: first * 4, instanceCount: Int(order.many))
            }
        }
    }

    private static func look(_ i: Int, _ name: String, _ library: MTLLibrary, _ device: MTLDevice) -> MTLRenderPipelineState? {
        let plan = MTLRenderPipelineDescriptor()
        plan.label = name
        plan.vertexFunction = library.makeFunction(name: name + "_vert")
        // Solid shadows need no colour at all; only leaves have holes to check for.
        plan.fragmentFunction = i == 0 ? nil : library.makeFunction(name: name + "_frag")
        plan.vertexDescriptor = shape(loose: i >= sprite, placed: i != ground && i != water && i < sprite)
        plan.depthAttachmentPixelFormat = depths
        if i >= ground {
            plan.rasterSampleCount = samples
            plan.isAlphaToCoverageEnabled = i == leaf || i == props
            guard let target = plan.colorAttachments[0] else { return nil }
            target.pixelFormat = colours
            if i >= water {
                target.isBlendingEnabled = true
                target.sourceRGBBlendFactor = .one
                target.sourceAlphaBlendFactor = .one
                target.destinationRGBBlendFactor = .oneMinusSourceAlpha
                target.destinationAlphaBlendFactor = .oneMinusSourceAlpha
            }
        }
        return try? device.makeRenderPipelineState(descriptor: plan)
    }

    /// How corners lie in memory. Sizes match game/stage.blood.
    private static func shape(loose: Bool, placed: Bool) -> MTLVertexDescriptor {
        let plan = MTLVertexDescriptor()
        func part(_ i: Int, _ format: MTLVertexFormat, _ offset: Int, _ buffer: Int) {
            plan.attributes[i].format = format
            plan.attributes[i].offset = offset
            plan.attributes[i].bufferIndex = buffer
        }
        part(0, .float3, 0, 0)
        if loose {
            part(1, .float2, 12, 0)
            part(2, .uchar4Normalized, 20, 0)
        } else {
            part(1, .char3Normalized, 12, 0)
            part(2, .ushort2Normalized, 16, 0)
            part(3, .uchar4Normalized, 20, 0)
        }
        plan.layouts[0].stride = 24
        if placed {
            for k in 0..<3 { part(4 + k, .float4, k * 16, 1) }
            part(7, .uchar4Normalized, 48, 1)
            part(8, .float3, 52, 1)
            plan.layouts[1].stride = 64
            plan.layouts[1].stepFunction = .perInstance
        }
        return plan
    }

    /// Unpacks a picture whose left half is colour and whose right half is the fourth channel in grey.
    private static func picture(_ name: String, _ format: MTLPixelFormat, _ device: MTLDevice) -> MTLTexture? {
        guard let file = Bundle.main.url(forResource: name, withExtension: "webp"), let source = CGImageSourceCreateWithURL(file as CFURL, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil), let space = image.colorSpace ?? CGColorSpace(name: CGColorSpace.sRGB) else { return nil }
        let both = image.width, wide = both / 2, high = image.height, row = both * 4
        var dots = [UInt8](repeating: 0, count: row * high)
        let drawn = dots.withUnsafeMutableBytes { all -> Bool in
            // The picture's own colour space, so no colour is converted.
            guard let page = CGContext(data: all.baseAddress, width: both, height: high, bitsPerComponent: 8, bytesPerRow: row, space: space,
                                       bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return false }
            page.draw(image, in: CGRect(x: 0, y: 0, width: both, height: high))
            for y in 0..<high { for x in 0..<wide { all[y * row + x * 4 + 3] = all[y * row + (x + wide) * 4] } }
            return true
        }
        let plan = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: format, width: wide, height: high, mipmapped: true)
        plan.usage = [.shaderRead, .renderTarget]
        guard drawn, let texture = device.makeTexture(descriptor: plan) else { return nil }
        texture.replace(region: MTLRegionMake2D(0, 0, wide, high), mipmapLevel: 0, withBytes: dots, bytesPerRow: row)
        return texture
    }
}
