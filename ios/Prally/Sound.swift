import AVFoundation
import os

/// Carries the game's sound to the loudspeaker. The mixer is the game's own (game/mixer.blood).
final class Sound {
    private static let rate = 48_000.0
    /// The most frames mixed in one go.
    private static let most = 1024

    private let mixer: UInt64
    private let engine = AVAudioEngine()
    /// The loudspeaker asks from a thread of its own. This keeps it and `hear` from using the mixer at the same moment.
    private let door = UnsafeMutablePointer<os_unfair_lock>.allocate(capacity: 1)
    private let both = UnsafeMutablePointer<Float>.allocate(capacity: Sound.most * 2)
    /// Starting and stopping can take a while, so they happen here and never hold up a picture.
    private let work = DispatchQueue(label: "sound")
    private var wanted = false
    private var news: [NSObjectProtocol] = []

    init?() {
        guard let sounds = Sound.file("sounds"), let music = Sound.file("music"),
              let format = AVAudioFormat(standardFormatWithSampleRate: Sound.rate, channels: 2) else { return nil }
        mixer = sounds.withUnsafeBytes { s in
            music.withUnsafeBytes { m in
                prally_mixer_open(s.bindMemory(to: UInt8.self).baseAddress, s.count, m.bindMemory(to: UInt8.self).baseAddress, m.count, Float(Sound.rate))
            }
        }
        door.initialize(to: os_unfair_lock())
        let mixer = self.mixer, door = self.door, both = self.both
        let source = AVAudioSourceNode(format: format) { _, _, frames, list in
            let sides = UnsafeMutableAudioBufferListPointer(list)
            guard sides.count == 2, let left = sides[0].mData?.assumingMemoryBound(to: Float.self),
                  let right = sides[1].mData?.assumingMemoryBound(to: Float.self) else { return noErr }
            var done = 0
            os_unfair_lock_lock(door)
            while done < Int(frames) {
                let n = min(Int(frames) - done, Sound.most)
                prally_mixer_mix(mixer, both, n * 2)
                for i in 0..<n {
                    left[done + i] = both[i * 2]
                    right[done + i] = both[i * 2 + 1]
                }
                done += n
            }
            os_unfair_lock_unlock(door)
            return noErr
        }
        engine.attach(source)
        engine.connect(source, to: engine.mainMixerNode, format: format)

        let centre = NotificationCenter.default
        // Headphones came or went. The engine has stopped, and finds the new loudspeaker when it starts again.
        news.append(centre.addObserver(forName: .AVAudioEngineConfigurationChange, object: engine, queue: nil) { [weak self] _ in self?.again() })
        // A call or an alarm is over.
        news.append(centre.addObserver(forName: AVAudioSession.interruptionNotification, object: nil, queue: nil) { [weak self] note in
            if note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.ended.rawValue { self?.again() }
        })
    }

    deinit {
        for one in news { NotificationCenter.default.removeObserver(one) }
        engine.stop()
        _ = prally_mixer_close(mixer)
        door.deallocate()
        both.deallocate()
    }

    /// Passes on what the game wants to be heard. Call it after every frame.
    func hear(_ game: UInt64) {
        os_unfair_lock_lock(door)
        prally_mixer_hear(mixer, game)
        os_unfair_lock_unlock(door)
    }

    func play() {
        work.async {
            self.wanted = true
            self.run()
        }
    }

    func rest() {
        work.async {
            self.wanted = false
            self.engine.pause()
            // Whatever the player was listening to may go on.
            try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
        }
    }

    private func again() { work.async { if self.wanted { self.run() } } }

    private func run() {
        let session = AVAudioSession.sharedInstance()
        do {
            // Obeys the phone's silent switch, as games should.
            try session.setCategory(.soloAmbient)
            try session.setActive(true)
            if !engine.isRunning { try engine.start() }
        } catch {
            // Something more important has the loudspeaker. The game goes on without sound until it is free.
            os_log("No sound: %{public}@", String(describing: error))
        }
    }

    private static func file(_ name: String) -> Data? {
        Bundle.main.url(forResource: name, withExtension: "bin").flatMap { try? Data(contentsOf: $0, options: .mappedIfSafe) }
    }
}
