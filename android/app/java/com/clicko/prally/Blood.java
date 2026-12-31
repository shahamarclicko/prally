package com.clicko.prally;

/**
 * The game itself, written in Blood (android/blood). Call everything from the drawing thread, except the functions about
 * a speaker: any thread may call those, and `synchronized` lets one in at a time.
 */
final class Blood {
    static { System.loadLibrary("prally"); }
    private Blood() {}

    static native long open();
    static native void close(long game);
    static native void resize(long game, float width, float height, float top, float bottom);
    static native void touch(long game, int finger, int phase, float x, float y);
    static native void letGo(long game);
    static native float buzz(long game);

    /** The player's choices in one number, to keep between visits: 1 north up, 2 no music, 4 no sound effects. */
    static native int choices(long game);
    static native void choose(long game, int bits);

    /** Unpacks all sounds from two parts of open files: descriptor, start and length of each. Takes a moment. */
    static native long speaker(int sounds, long soundsAt, long soundsBytes, int music, long musicAt, long musicBytes);
    /** Passes on what the game wants to be heard. Call it after every frame. */
    static synchronized native void hear(long speaker, long game);
    /** Fills the loudspeaker. Returns how many milliseconds may pass until the next call, or 0 if there is none to fill. */
    static synchronized native int play(long speaker);
    /** Lets go of the loudspeaker. The next `play` takes it again. */
    static synchronized native void hush(long speaker);

    /** Fills the bound vertex buffer, index buffer and picture with the ground. Returns how long the order is. */
    static native int ground(long game, int mostCorners, int mostOrder);
    /** Moves the game on. Returns how many drawing orders the new picture has. */
    static native int frame(long game, float seconds);
    /** Copies a list into the buffer bound for it: 0 light, 1 models placed, 2 loose corners. */
    static native void send(long game, int what, int most);
    /** One drawing order: pass 1 bit, look 4, first 20, count 17, from 11, many 11. */
    static native long batch(long game, int i);
}
