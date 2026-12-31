"""One small picture that all water is painted with. Red and green: how the surface slopes, blue: a net of thin bright lines
for foam and for sunlight on the river bed, alpha: height. It repeats without a seam in both directions."""
import numpy as np
from PIL import Image
from kit import OUT

N = 256


def field(seed, low, high, fall):
    """Smooth noise with waves between `low` and `high` to the tile."""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(N, 1 / N); kx, ky = np.meshgrid(f, f); k = np.hypot(kx, ky); k[0, 0] = 1
    s = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * k ** -fall * ((k >= low) & (k <= high)); h = np.fft.ifft2(s).real; h -= h.mean(); return h / h.std(), np.fft.ifft2(1j * kx * np.fft.fft2(h / h.std())).real, np.fft.ifft2(1j * ky * np.fft.fft2(h / h.std())).real


def net(seed, many, width):
    """Lines half way between scattered points, bent by noise: the pattern of foam, and of light under water."""
    r = np.random.default_rng(seed); p = r.random((many, 2)) * N; y, x = np.mgrid[0:N, 0:N].astype(float); x += field(seed + 1, 2, 9, 1.2)[0] * 5; y += field(seed + 2, 2, 9, 1.2)[0] * 5
    d = np.full((2, N, N), 1e9)
    for q in p:
        dx = np.abs(x - q[0]) % N; dy = np.abs(y - q[1]) % N; e = np.hypot(np.minimum(dx, N - dx), np.minimum(dy, N - dy)); near = e < d[0]; d[1] = np.where(near, d[0], np.minimum(d[1], e)); d[0] = np.where(near, e, d[0])
    return np.exp(-((d[1] - d[0]) / width) ** 1.3)


def main():
    h, sx, sy = field(5, 2, 42, 2.05); k = .5 / (3.2 * np.hypot(sx, sy).std() + np.hypot(sx, sy).mean()); a = np.clip(net(11, 46, 5.0) * .8 + net(17, 120, 2.6) * .45, 0, 1)
    im = np.stack([.5 + sx * k, .5 + sy * k, a, np.clip(.5 + h * .17, 0, 1)], -1); Image.fromarray((np.clip(im, 0, 1) * 255).round().astype(np.uint8)).save(f'{OUT}/waves.png'); print('waves.png, slopes', round(float(np.hypot(sx * k, sy * k).std()), 3))


if __name__ == '__main__': main()
