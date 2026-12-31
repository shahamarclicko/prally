package com.clicko.prally;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.opengl.GLES30;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;

/**
 * Draws what the game asks for, in the order it asks. The game decides everything that is in the picture;
 * this class only loads the models and pictures once and then follows the list. web/index.html does the same.
 */
final class Paint {
    /** Where the files in the assets folder come from. */
    interface Files { InputStream open(String name) throws IOException; }

    /** Pictures, and the texture slot each one keeps for good. The last three are read as they are: two are already in screen
     *  colours, and the third holds numbers. */
    private static final String[] PICTURES = {"grass", "meadow", "dirt", "rough", "rock", "props", "cars", "leaves", "sprites", "badge", "waves"};
    private static final int WAVES = 10, MAP = 11, SHADE = 12, SHADE_DOTS = 2048, MAP_WIDE = 1040, MAP_HIGH = 832;
    /** Looks, in the order of shaders/build.py. */
    private static final int GROUND = 2, PROPS = 3, LEAF = 6, WATER = 7, SPRITE = 8, GLASS = 9;
    /** Sizes in bytes match game/stage.blood. */
    private static final int CORNER = 24, THING = 64, LIGHT = 256;
    private static final int CORNERS = 125000, ORDER = 640000, THINGS = 2048, LOOSE = 60000;

    private final int[] looks;
    private final int ground, solid, loose, light, placed, scraps, dark;

    Paint(Files files, long game) throws IOException {
        String[] parts = new String(read(files, "looks.txt"), "UTF-8").split("(?m)^=== \\w+ (vert|frag)\n");
        looks = new int[(parts.length - 1) / 2];
        int[] smooth = new int[1];
        GLES30.glGetIntegerv(GLES30.GL_SAMPLES, smooth, 0);
        for (int i = 0; i < looks.length; i++) {
            // Without smoothed edges, things in front of the player's car are made see-through dot by dot instead.
            String frag = smooth[0] > 1 ? parts[2 + i * 2] : parts[2 + i * 2].replaceFirst("\n", "\n#define COARSE\n");
            looks[i] = program(parts[1 + i * 2], frag, i);
        }

        ByteBuffer dots = ByteBuffer.allocateDirect(2048 * 3072 * 4).order(ByteOrder.nativeOrder());
        for (int slot = 0; slot < PICTURES.length; slot++) picture(files, slot, dots);

        ByteBuffer models = direct(read(files, "models.bin"));
        int many = models.getInt(0), links = models.getInt(4);
        ground = array();
        buffer(GLES30.GL_ARRAY_BUFFER, CORNERS * CORNER, null, GLES30.GL_STATIC_DRAW);
        shape();
        buffer(GLES30.GL_ELEMENT_ARRAY_BUFFER, ORDER * 4, null, GLES30.GL_STATIC_DRAW);
        texture(MAP);
        GLES30.glTexStorage2D(GLES30.GL_TEXTURE_2D, 1, GLES30.GL_RGBA8, MAP_WIDE, MAP_HIGH);
        filter(GLES30.GL_LINEAR, GLES30.GL_CLAMP_TO_EDGE);
        if (Blood.ground(game, CORNERS, ORDER) == 0) throw new IllegalStateException("The ground does not fit");

        solid = array();
        models.position(8).limit(8 + many * CORNER);
        buffer(GLES30.GL_ARRAY_BUFFER, many * CORNER, models.slice(), GLES30.GL_STATIC_DRAW);
        shape();
        models.limit(8 + many * CORNER + links * 4).position(8 + many * CORNER);
        buffer(GLES30.GL_ELEMENT_ARRAY_BUFFER, links * 4, models.slice(), GLES30.GL_STATIC_DRAW);
        placed = buffer(GLES30.GL_ARRAY_BUFFER, THINGS * THING, null, GLES30.GL_STREAM_DRAW);
        for (int i = 4; i < 9; i++) {
            GLES30.glEnableVertexAttribArray(i);
            GLES30.glVertexAttribDivisor(i, 1);
        }

        loose = array();
        scraps = buffer(GLES30.GL_ARRAY_BUFFER, LOOSE * CORNER, null, GLES30.GL_STREAM_DRAW);
        for (int i = 0; i < 3; i++) GLES30.glEnableVertexAttribArray(i);
        GLES30.glVertexAttribPointer(0, 3, GLES30.GL_FLOAT, false, CORNER, 0);
        GLES30.glVertexAttribPointer(1, 2, GLES30.GL_FLOAT, false, CORNER, 12);
        GLES30.glVertexAttribPointer(2, 4, GLES30.GL_UNSIGNED_BYTE, true, CORNER, 20);
        GLES30.glBindVertexArray(0);

        // The picture the sun sees: how far everything is from it.
        int shade = texture(SHADE);
        GLES30.glTexStorage2D(GLES30.GL_TEXTURE_2D, 1, GLES30.GL_DEPTH_COMPONENT24, SHADE_DOTS, SHADE_DOTS);
        filter(GLES30.GL_LINEAR, GLES30.GL_CLAMP_TO_EDGE);
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_COMPARE_MODE, GLES30.GL_COMPARE_REF_TO_TEXTURE);
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_COMPARE_FUNC, GLES30.GL_LEQUAL);
        int[] n = new int[1];
        GLES30.glGenFramebuffers(1, n, 0);
        dark = n[0];
        GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, dark);
        GLES30.glFramebufferTexture2D(GLES30.GL_FRAMEBUFFER, GLES30.GL_DEPTH_ATTACHMENT, GLES30.GL_TEXTURE_2D, shade, 0);
        GLES30.glDrawBuffers(1, new int[] {GLES30.GL_NONE}, 0);
        GLES30.glReadBuffer(GLES30.GL_NONE);
        GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0);

        light = buffer(GLES30.GL_UNIFORM_BUFFER, LIGHT, null, GLES30.GL_STREAM_DRAW);
        GLES30.glBindBufferBase(GLES30.GL_UNIFORM_BUFFER, 0, light);
        for (int look : looks) wire(look);
    }

    /** Draws the picture `Blood.frame` set up, which has `orders` drawing orders. */
    void draw(long game, int orders, int width, int height) {
        GLES30.glBindBuffer(GLES30.GL_UNIFORM_BUFFER, light);
        GLES30.glBufferData(GLES30.GL_UNIFORM_BUFFER, LIGHT, null, GLES30.GL_STREAM_DRAW);
        Blood.send(game, 0, LIGHT);
        // A fresh block each frame, so the chip never waits for the last picture.
        GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, scraps);
        GLES30.glBufferData(GLES30.GL_ARRAY_BUFFER, LOOSE * CORNER, null, GLES30.GL_STREAM_DRAW);
        Blood.send(game, 2, LOOSE);
        GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, placed);
        GLES30.glBufferData(GLES30.GL_ARRAY_BUFFER, THINGS * THING, null, GLES30.GL_STREAM_DRAW);
        Blood.send(game, 1, THINGS);

        int pass = -1, look = -1;
        for (int i = 0; i < orders; i++) {
            long order = Blood.batch(game, i);
            int where = (int) (order >>> 63), how = (int) (order >>> 59) & 15, first = (int) (order >>> 39) & 0xfffff;
            int count = (int) (order >>> 22) & 0x1ffff, from = (int) (order >>> 11) & 0x7ff, many = (int) order & 0x7ff;
            if (where != pass) {
                pass = where;
                look = -1;
                begin(pass, width, height);
            }
            if (how != look) {
                look = how;
                prepare(pass, look);
            }
            if (how >= SPRITE) {
                GLES30.glDrawArrays(GLES30.GL_TRIANGLES, first, count);
            } else if (how == GROUND || how == WATER) {
                GLES30.glDrawElements(GLES30.GL_TRIANGLES, count, GLES30.GL_UNSIGNED_INT, first * 4);
            } else {
                int at = from * THING;
                for (int k = 0; k < 3; k++) GLES30.glVertexAttribPointer(4 + k, 4, GLES30.GL_FLOAT, false, THING, at + k * 16);
                GLES30.glVertexAttribPointer(7, 4, GLES30.GL_UNSIGNED_BYTE, true, THING, at + 48);
                GLES30.glVertexAttribPointer(8, 3, GLES30.GL_FLOAT, false, THING, at + 52);
                GLES30.glDrawElementsInstanced(GLES30.GL_TRIANGLES, count, GLES30.GL_UNSIGNED_INT, first * 4, many);
            }
        }
        GLES30.glDepthMask(true);
        GLES30.glBindVertexArray(0);
    }

    private void begin(int pass, int width, int height) {
        GLES30.glDisable(GLES30.GL_BLEND);
        GLES30.glDisable(GLES30.GL_SAMPLE_ALPHA_TO_COVERAGE);
        GLES30.glEnable(GLES30.GL_DEPTH_TEST);
        GLES30.glDepthMask(true);
        if (pass == 0) {
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, dark);
            GLES30.glViewport(0, 0, SHADE_DOTS, SHADE_DOTS);
            GLES30.glClear(GLES30.GL_DEPTH_BUFFER_BIT);
            GLES30.glEnable(GLES30.GL_POLYGON_OFFSET_FILL);
            GLES30.glPolygonOffset(1.6f, 4f);
        } else {
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, 0);
            GLES30.glViewport(0, 0, width, height);
            GLES30.glDisable(GLES30.GL_POLYGON_OFFSET_FILL);
            GLES30.glClearColor(0.55f, 0.62f, 0.64f, 1f);
            GLES30.glClear(GLES30.GL_COLOR_BUFFER_BIT | GLES30.GL_DEPTH_BUFFER_BIT);
        }
    }

    private void prepare(int pass, int look) {
        GLES30.glUseProgram(looks[look]);
        boolean land = look == GROUND || look == WATER;
        GLES30.glBindVertexArray(land ? ground : look >= SPRITE ? loose : solid);
        if (!land && look < SPRITE) GLES30.glBindBuffer(GLES30.GL_ARRAY_BUFFER, placed);
        turn(GLES30.GL_CULL_FACE, pass == 1 && look >= PROPS && look < LEAF);
        if (pass == 0) return;
        turn(GLES30.GL_SAMPLE_ALPHA_TO_COVERAGE, look == LEAF || look == PROPS);
        if (look >= WATER) {
            GLES30.glEnable(GLES30.GL_BLEND);
            GLES30.glBlendFunc(GLES30.GL_ONE, GLES30.GL_ONE_MINUS_SRC_ALPHA);
            GLES30.glDepthMask(false);
        }
        if (look == GLASS) GLES30.glDisable(GLES30.GL_DEPTH_TEST);
    }

    private static void turn(int what, boolean on) { if (on) GLES30.glEnable(what); else GLES30.glDisable(what); }

    private static int program(String vert, String frag, int look) {
        int p = GLES30.glCreateProgram();
        int[] shaders = {shader(GLES30.GL_VERTEX_SHADER, vert, look), shader(GLES30.GL_FRAGMENT_SHADER, frag, look)};
        for (int s : shaders) GLES30.glAttachShader(p, s);
        GLES30.glLinkProgram(p);
        int[] ok = new int[1];
        GLES30.glGetProgramiv(p, GLES30.GL_LINK_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("look " + look + ": " + GLES30.glGetProgramInfoLog(p));
        for (int s : shaders) GLES30.glDeleteShader(s);
        return p;
    }

    private static int shader(int kind, String source, int look) {
        int s = GLES30.glCreateShader(kind);
        GLES30.glShaderSource(s, source);
        GLES30.glCompileShader(s);
        int[] ok = new int[1];
        GLES30.glGetShaderiv(s, GLES30.GL_COMPILE_STATUS, ok, 0);
        if (ok[0] == 0) throw new IllegalStateException("look " + look + ": " + GLES30.glGetShaderInfoLog(s));
        return s;
    }

    /** Tells a look where its light and its pictures are. These never change. */
    private static void wire(int program) {
        GLES30.glUseProgram(program);
        int block = GLES30.glGetUniformBlockIndex(program, "Frame");
        if (block != GLES30.GL_INVALID_INDEX) GLES30.glUniformBlockBinding(program, block, 0);
        for (int slot = 0; slot < PICTURES.length; slot++) aim(program, PICTURES[slot], slot);
        aim(program, "map", MAP);
        aim(program, "shade", SHADE);
    }

    private static void aim(int program, String name, int slot) {
        int at = GLES30.glGetUniformLocation(program, name);
        if (at >= 0) GLES30.glUniform1i(at, slot);
    }

    private static int array() {
        int[] n = new int[1];
        GLES30.glGenVertexArrays(1, n, 0);
        GLES30.glBindVertexArray(n[0]);
        return n[0];
    }

    private static int buffer(int kind, int bytes, ByteBuffer data, int use) {
        int[] n = new int[1];
        GLES30.glGenBuffers(1, n, 0);
        GLES30.glBindBuffer(kind, n[0]);
        GLES30.glBufferData(kind, bytes, data, use);
        return n[0];
    }

    /** The layout of a model's corner: place, normal, texture place, four marks. */
    private static void shape() {
        for (int i = 0; i < 4; i++) GLES30.glEnableVertexAttribArray(i);
        GLES30.glVertexAttribPointer(0, 3, GLES30.GL_FLOAT, false, CORNER, 0);
        GLES30.glVertexAttribPointer(1, 3, GLES30.GL_BYTE, true, CORNER, 12);
        GLES30.glVertexAttribPointer(2, 2, GLES30.GL_UNSIGNED_SHORT, true, CORNER, 16);
        GLES30.glVertexAttribPointer(3, 4, GLES30.GL_UNSIGNED_BYTE, true, CORNER, 20);
    }

    private static int texture(int slot) {
        int[] n = new int[1];
        GLES30.glGenTextures(1, n, 0);
        GLES30.glActiveTexture(GLES30.GL_TEXTURE0 + slot);
        GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, n[0]);
        return n[0];
    }

    private static void filter(int small, int wrap) {
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MIN_FILTER, small);
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MAG_FILTER, GLES30.GL_LINEAR);
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_S, wrap);
        GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_WRAP_T, wrap);
    }

    private static void picture(Files files, int slot, ByteBuffer dots) throws IOException {
        BitmapFactory.Options plain = new BitmapFactory.Options();
        // The fourth channel is height or gloss here, not only see-through, so the colours must stay as they are.
        plain.inPremultiplied = false;
        plain.inScaled = false;
        plain.inPreferredConfig = Bitmap.Config.ARGB_8888;
        Bitmap image;
        try (InputStream in = files.open(PICTURES[slot] + ".webp")) { image = BitmapFactory.decodeStream(in, null, plain); }
        if (image == null) throw new IOException("Cannot read " + PICTURES[slot]);
        dots.clear();
        image.copyPixelsToBuffer(dots);
        dots.flip();
        texture(slot);
        GLES30.glPixelStorei(GLES30.GL_UNPACK_ALIGNMENT, 4);
        GLES30.glTexImage2D(GLES30.GL_TEXTURE_2D, 0, slot < 8 ? GLES30.GL_SRGB8_ALPHA8 : GLES30.GL_RGBA8, image.getWidth(), image.getHeight(), 0,
                GLES30.GL_RGBA, GLES30.GL_UNSIGNED_BYTE, dots);
        GLES30.glGenerateMipmap(GLES30.GL_TEXTURE_2D);
        filter(GLES30.GL_LINEAR_MIPMAP_LINEAR, slot < 5 || slot == WAVES ? GLES30.GL_REPEAT : GLES30.GL_CLAMP_TO_EDGE);
        String extras = GLES30.glGetString(GLES30.GL_EXTENSIONS);
        if (slot < 7 && extras != null && extras.contains("GL_EXT_texture_filter_anisotropic")) GLES30.glTexParameterf(GLES30.GL_TEXTURE_2D, 0x84FE, 4f);
        image.recycle();
    }

    private static ByteBuffer direct(byte[] bytes) {
        ByteBuffer b = ByteBuffer.allocateDirect(bytes.length).order(ByteOrder.nativeOrder());
        b.put(bytes).flip();
        return b;
    }

    private static byte[] read(Files files, String name) throws IOException {
        try (InputStream in = files.open(name)) {
            ByteArrayOutputStream all = new ByteArrayOutputStream();
            byte[] part = new byte[65536];
            for (int n; (n = in.read(part)) > 0; ) all.write(part, 0, n);
            return all.toByteArray();
        }
    }
}
