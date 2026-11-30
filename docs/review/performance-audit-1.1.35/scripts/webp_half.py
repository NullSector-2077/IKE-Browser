import struct, sys, time
from PIL import Image
def durations(path):
    b = open(path, 'rb').read(); p = 12; out = []
    while p < len(b):
        t = b[p:p+4]; n = struct.unpack('<I', b[p+4:p+8])[0]
        if t == b'ANMF': out.append(int.from_bytes(b[p+8+12:p+8+15], 'little'))
        p += 8 + n + (n & 1)
    return out
src, dst, scale = sys.argv[1], sys.argv[2], float(sys.argv[3])
im = Image.open(src); d = durations(src); frames = []
for i in range(im.n_frames):
    im.seek(i); f = im.convert('RGBA')
    if scale != 1:
        f = f.resize((round(f.width * scale), round(f.height * scale)), Image.Resampling.LANCZOS)
    frames.append(f)
t = time.time()
frames[0].save(dst, save_all=True, append_images=frames[1:], duration=d, loop=0, lossless=True, method=4, quality=80)
print(dst, frames[0].size, len(frames), sum(d), 'ms', round(time.time()-t,1), 's')
