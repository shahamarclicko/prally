import MetalKit
import UIKit

/// Gives the game a screen, fingers and a buzz. The rules, picture and sound come from Blood (host/host.blood). Paint draws, Sound plays.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication, configurationForConnecting session: UISceneSession,
                     options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let scene = UISceneConfiguration(name: nil, sessionRole: session.role)
        scene.delegateClass = SceneDelegate.self
        return scene
    }
}

final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?
    private let game = GameController()

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: scene)
        window.rootViewController = game
        window.makeKeyAndVisible()
        self.window = window
    }

    func sceneDidBecomeActive(_ scene: UIScene) { game.screen?.wake() }
    func sceneWillResignActive(_ scene: UIScene) { game.screen?.sleep() }
}

final class GameController: UIViewController {
    private(set) var screen: GameView?

    override func loadView() {
        if let device = MTLCreateSystemDefaultDevice(), let screen = GameView(on: device) {
            self.screen = screen
            view = screen
        } else {
            let words = UILabel()
            words.text = "Prally could not start its graphics on this device."
            words.textAlignment = .center
            words.numberOfLines = 0
            view = words
        }
    }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        UIApplication.shared.isIdleTimerDisabled = true
    }

    override var prefersStatusBarHidden: Bool { true }
    override var prefersHomeIndicatorAutoHidden: Bool { true }
    // The steering buttons sit where the system's edge swipes start, so the first swipe belongs to the game.
    override var preferredScreenEdgesDeferringSystemGestures: UIRectEdge { .all }
    override var supportedInterfaceOrientations: UIInterfaceOrientationMask { .portrait }
}

final class GameView: MTKView, MTKViewDelegate {
    private let game = prally_open()
    private let queue: MTLCommandQueue
    private let paint: Paint
    private let sound = Sound()
    private let free = DispatchSemaphore(value: Paint.inFlight)
    private let thud = UIImpactFeedbackGenerator(style: .medium)
    private var turn = 0
    private var last: CFTimeInterval = 0
    private var slow = 0
    private var fingers: [ObjectIdentifier: UInt32] = [:]
    private var nextFinger: UInt32 = 0
    /// The player's choices, kept from last time: camera, music and sound.
    private var choices = UInt32(truncatingIfNeeded: UserDefaults.standard.integer(forKey: "choices"))

    init?(on device: MTLDevice) {
        guard let queue = device.makeCommandQueue(), let paint = Paint(on: device, queue: queue, game: game) else { return nil }
        self.queue = queue
        self.paint = paint
        super.init(frame: .zero, device: device)
        colorPixelFormat = Paint.colours
        depthStencilPixelFormat = Paint.depths
        sampleCount = Paint.samples
        clearColor = MTLClearColor(red: 0.55, green: 0.62, blue: 0.64, alpha: 1)
        preferredFramesPerSecond = 60
        isMultipleTouchEnabled = true
        delegate = self
        prally_choose(game, choices)
    }

    @available(*, unavailable)
    required init(coder: NSCoder) { fatalError("made in code only") }

    deinit { _ = prally_close(game) }

    func wake() {
        last = 0
        isPaused = false
        sound?.play()
    }

    func sleep() {
        fingers.removeAll()
        prally_let_go(game)
        isPaused = true
        sound?.rest()
    }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        // Beyond about 2.25 dots a point the eye sees no difference, but the graphics chip does.
        if let screen = window?.screen { contentScaleFactor = min(screen.scale, 2.25) }
    }

    private func fit() {
        prally_resize(game, Float(bounds.width), Float(bounds.height), Float(safeAreaInsets.top), Float(max(safeAreaInsets.bottom, 16)))
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        fit()
    }

    override func safeAreaInsetsDidChange() {
        super.safeAreaInsetsDidChange()
        fit()
    }

    func mtkView(_ view: MTKView, drawableSizeWillChange size: CGSize) {}

    func draw(in view: MTKView) {
        // Wait until the graphics chip is done with the oldest lists before writing over them.
        free.wait()
        guard let commands = queue.makeCommandBuffer() else {
            free.signal()
            return
        }
        let free = self.free
        commands.addCompletedHandler { _ in free.signal() }

        let now = CACurrentMediaTime()
        let seconds = last == 0 ? 0 : min(now - last, 0.1)
        last = now
        turn = (turn + 1) % Paint.inFlight
        prally_frame(game, Float(seconds))
        sound?.hear(game)
        if let screen = currentRenderPassDescriptor {
            paint.draw(with: commands, onto: screen, turn: turn)
            if let drawable = currentDrawable { commands.present(drawable) }
        }
        commands.commit()
        keepUp(seconds)

        let buzz = prally_buzz(game)
        if buzz > 0.05 { thud.impactOccurred(intensity: CGFloat(min(buzz, 1))) }

        let chosen = prally_choices(game)
        if chosen != choices {
            choices = chosen
            UserDefaults.standard.set(Int(chosen), forKey: "choices")
        }
    }

    /// Six slow pictures in ten, and the next ones get a little coarser.
    private func keepUp(_ seconds: Double) {
        slow = max(0, slow + (seconds > 0.021 ? 2 : -3))
        if slow < 180 || contentScaleFactor < 1.2 { return }
        slow = 0
        contentScaleFactor *= 0.84
    }

    private func send(_ touches: Set<UITouch>, _ phase: UInt32) {
        for touch in touches {
            let who = ObjectIdentifier(touch)
            if phase == 0 {
                fingers[who] = nextFinger
                nextFinger &+= 1
            }
            guard let finger = fingers[who] else { continue }
            let at = touch.location(in: self)
            prally_touch(game, finger, phase, Float(at.x), Float(at.y))
            if phase == 2 { fingers[who] = nil }
        }
    }

    override func touchesBegan(_ touches: Set<UITouch>, with event: UIEvent?) { send(touches, 0) }
    override func touchesMoved(_ touches: Set<UITouch>, with event: UIEvent?) { send(touches, 1) }
    override func touchesEnded(_ touches: Set<UITouch>, with event: UIEvent?) { send(touches, 2) }
    override func touchesCancelled(_ touches: Set<UITouch>, with event: UIEvent?) { send(touches, 2) }
}
