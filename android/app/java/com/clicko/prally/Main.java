package com.clicko.prally;

import android.app.Activity;
import android.content.res.AssetFileDescriptor;
import android.graphics.Rect;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.opengl.GLSurfaceView;
import android.os.Build;
import android.os.Bundle;
import android.os.Process;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.util.Log;
import android.view.DisplayCutout;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowManager;
import java.io.IOException;
import java.util.Collections;
import javax.microedition.khronos.egl.EGL10;
import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.egl.EGLDisplay;
import javax.microedition.khronos.opengles.GL10;

/** Gives the game a screen, fingers, a loudspeaker and a buzz. The rules, picture and sound come from Blood, and Paint draws it. */
public final class Main extends Activity implements GLSurfaceView.Renderer {
    private GLSurfaceView view;
    private Vibrator vibrator;
    private float density;
    private volatile int top, bottom;

    // Only the drawing thread touches these.
    private long game, last;
    private Paint paint;
    private int width, height, slow, seen, choices;

    /** Picture dots for each dot of the screen. Goes down when the phone cannot keep up. */
    private volatile float sharp;

    /** All the sounds, unpacked, or 0 until they are. Kept while Android keeps the app, so coming back is quick. */
    private static volatile long speaker;
    private AudioManager audio;
    private AudioFocusRequest wish;
    private Player player;

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        // The volume keys change what the game uses, also while nothing sounds.
        setVolumeControlStream(AudioManager.STREAM_MUSIC);
        audio = getSystemService(AudioManager.class);
        wish = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                .setOnAudioFocusChangeListener(this::share).build();
        density = getResources().getDisplayMetrics().density;
        // Beyond about 2.25 dots a point the eye sees no difference, but the graphics chip does.
        sharp = Math.min(1f, 2.25f / density);
        vibrator = getSystemService(Vibrator.class);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        view = new GLSurfaceView(this);
        view.setEGLContextClientVersion(3);
        view.setEGLConfigChooser(Main::choose);
        view.setPreserveEGLContextOnPause(true);
        view.setRenderer(this);
        view.setOnTouchListener((v, e) -> touch(e));
        view.setOnApplyWindowInsetsListener((v, insets) -> {
            DisplayCutout cutout = insets.getDisplayCutout();
            top = cutout == null ? 0 : cutout.getSafeInsetTop();
            bottom = cutout == null ? 0 : cutout.getSafeInsetBottom();
            view.queueEvent(this::fit);
            return insets;
        });
        view.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            // The left arrow sits where Android's back swipe starts, so ask for that strip.
            if (Build.VERSION.SDK_INT >= 29) v.setSystemGestureExclusionRects(Collections.singletonList(
                    new Rect(0, b - Math.round(200 * density), Math.round(60 * density), b)));
            v.post(this::scale);
        });
        setContentView(view);
    }

    /** Asks for a picture smaller than the screen, which the phone enlarges for free. Runs on the main thread. */
    private void scale() {
        int w = Math.round(view.getWidth() * sharp), h = Math.round(view.getHeight() * sharp);
        if (w > 0 && h > 0) view.getHolder().setFixedSize(w, h);
        view.queueEvent(this::fit);
    }

    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) hideBars();
        else view.queueEvent(() -> { if (game != 0) Blood.letGo(game); });
    }

    @SuppressWarnings("deprecation") // The replacement needs Android 11.
    private void hideBars() {
        view.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    @Override protected void onPause() {
        audio.abandonAudioFocusRequest(wish);
        silence();
        view.queueEvent(() -> { if (game != 0) Blood.letGo(game); });
        view.onPause();
        super.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        view.onResume();
        if (audio.requestAudioFocus(wish) == AudioManager.AUDIOFOCUS_REQUEST_GRANTED) share(AudioManager.AUDIOFOCUS_GAIN);
    }

    @Override protected void onDestroy() {
        view.queueEvent(() -> { if (game != 0) { Blood.close(game); game = 0; } });
        super.onDestroy();
    }

    /** Falls silent while a call or another app needs the loudspeaker. Android itself turns the game down for short notices. */
    private void share(int change) {
        if (change == AudioManager.AUDIOFOCUS_GAIN) {
            if (player == null) (player = new Player()).start();
        } else if (change == AudioManager.AUDIOFOCUS_LOSS || change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
            silence();
        }
    }

    private void silence() {
        if (player == null) return;
        player.on = false;
        player.interrupt();
        try { player.join(2000); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        player = null;
    }

    /** Keeps the loudspeaker supplied, on a thread of its own so that a slow picture never makes the sound stutter. */
    private final class Player extends Thread {
        volatile boolean on = true;

        Player() { super("sound"); }

        @Override public void run() {
            Process.setThreadPriority(Process.THREAD_PRIORITY_URGENT_AUDIO);
            synchronized (Main.class) { if (speaker == 0) unpack(); }
            while (on && speaker != 0) {
                int wait = Blood.play(speaker);
                try { sleep(wait == 0 ? 500 : wait); } catch (InterruptedException e) { break; }
            }
            if (speaker != 0) Blood.hush(speaker);
        }

        private void unpack() {
            try (AssetFileDescriptor sounds = getAssets().openFd("sounds.bin"); AssetFileDescriptor music = getAssets().openFd("music.bin")) {
                speaker = Blood.speaker(sounds.getParcelFileDescriptor().getFd(), sounds.getStartOffset(), sounds.getLength(),
                        music.getParcelFileDescriptor().getFd(), music.getStartOffset(), music.getLength());
            } catch (IOException e) {
                // The game can do without sound.
                Log.w("Prally", "No sound", e);
            }
        }
    }

    private boolean touch(MotionEvent e) {
        int what = e.getActionMasked();
        if (what == MotionEvent.ACTION_CANCEL) {
            for (int i = 0; i < e.getPointerCount(); i++) send(e, i, 2);
        } else if (what == MotionEvent.ACTION_MOVE) {
            for (int i = 0; i < e.getPointerCount(); i++) send(e, i, 1);
        } else if (what == MotionEvent.ACTION_DOWN || what == MotionEvent.ACTION_POINTER_DOWN) {
            send(e, e.getActionIndex(), 0);
        } else if (what == MotionEvent.ACTION_UP || what == MotionEvent.ACTION_POINTER_UP) {
            send(e, e.getActionIndex(), 2);
        }
        return true;
    }

    private void send(MotionEvent e, int index, int phase) {
        int finger = e.getPointerId(index);
        float x = e.getX(index) / density, y = e.getY(index) / density;
        view.queueEvent(() -> { if (game != 0) Blood.touch(game, finger, phase, x, y); });
    }

    /** Smooth edges if the phone offers them, plain ones if not. */
    private static EGLConfig choose(EGL10 egl, EGLDisplay display) {
        for (int samples : new int[] {4, 2, 0}) {
            int[] want = {EGL10.EGL_RED_SIZE, 8, EGL10.EGL_GREEN_SIZE, 8, EGL10.EGL_BLUE_SIZE, 8,
                    EGL10.EGL_DEPTH_SIZE, 24, EGL10.EGL_RENDERABLE_TYPE, 0x40 /* OpenGL ES 3 */, EGL10.EGL_SAMPLE_BUFFERS, samples > 0 ? 1 : 0,
                    EGL10.EGL_SAMPLES, samples, EGL10.EGL_NONE};
            EGLConfig[] found = new EGLConfig[1];
            int[] count = new int[1];
            if (egl.eglChooseConfig(display, want, found, 1, count) && count[0] > 0) return found[0];
        }
        throw new IllegalStateException("This phone has no OpenGL ES 3 screen mode");
    }

    @Override public void onSurfaceCreated(GL10 unused, EGLConfig config) {
        if (game == 0) {
            game = Blood.open();
            choices = getPreferences(MODE_PRIVATE).getInt("choices", 0);
            Blood.choose(game, choices);
        }
        try {
            paint = new Paint(getAssets()::open, game);
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
        last = 0;
    }

    @Override public void onSurfaceChanged(GL10 unused, int w, int h) {
        width = w;
        height = h;
        SurfaceHolder holder = view.getHolder();
        // Sixty pictures a second is plenty, and spares the battery on faster screens.
        if (Build.VERSION.SDK_INT >= 30) holder.getSurface().setFrameRate(60f, Surface.FRAME_RATE_COMPATIBILITY_DEFAULT);
        fit();
    }

    private void fit() {
        int w = view.getWidth(), h = view.getHeight();
        if (game != 0 && w > 0 && h > 0) Blood.resize(game, w / density, h / density, top / density, Math.max(bottom / density, 16f));
    }

    @Override public void onDrawFrame(GL10 unused) {
        long now = System.nanoTime();
        float seconds = last == 0 ? 0f : Math.min((now - last) / 1e9f, 0.1f);
        last = now;
        paint.draw(game, Blood.frame(game, seconds), width, height);
        long sounds = speaker;
        if (sounds != 0) Blood.hear(sounds, game);
        keepUp(seconds);
        int chosen = Blood.choices(game);
        if (chosen != choices) getPreferences(MODE_PRIVATE).edit().putInt("choices", choices = chosen).apply();
        float buzz = Blood.buzz(game);
        if (buzz > 0.05f && vibrator != null && vibrator.hasVibrator()) {
            int strength = vibrator.hasAmplitudeControl() ? Math.max(1, Math.min(255, Math.round(buzz * 255))) : VibrationEffect.DEFAULT_AMPLITUDE;
            vibrator.vibrate(VibrationEffect.createOneShot(Math.round(12 + buzz * 60), strength));
        }
    }

    /** Six slow pictures in ten, and the next ones get a little coarser. */
    private void keepUp(float seconds) {
        if (++seen < 90) return;
        slow = Math.max(0, slow + (seconds > 0.021f ? 2 : -3));
        if (slow < 180 || sharp * density < 1.2f) return;
        slow = 0;
        sharp *= 0.84f;
        view.post(this::scale);
    }
}
