"""Software-only renders: pyrender on OSMesa (Mesa llvmpipe in host memory). OSMesa never opens /dev/dri or the GPU
(EGL was rejected: Mesa's EGL probed the NVIDIA DRM node). Must be started via render.sh (sets LD_LIBRARY_PATH to
the extracted libosmesa6). Usage: render.sh in.stl out.png [size]"""
import os
os.environ["PYOPENGL_PLATFORM"] = "osmesa"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import sys, numpy as np, trimesh, pyrender
from OpenGL import GL

def look_at(eye, target, up=(0, 0, 1)):
    f = np.asarray(target, float) - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    M = np.eye(4); M[:3, 0] = r; M[:3, 1] = u; M[:3, 2] = -f; M[:3, 3] = eye
    return M

def render(stl, png, size=900, color=(0.93, 0.62, 0.28)):
    tm = trimesh.load(stl, force="mesh")
    tm.apply_translation(-tm.bounding_box.centroid)
    ext = float(np.max(tm.extents))
    mat = pyrender.MetallicRoughnessMaterial(baseColorFactor=(*color, 1.0), metallicFactor=0.05, roughnessFactor=0.55)
    sc = pyrender.Scene(bg_color=(0.07, 0.075, 0.09, 1.0), ambient_light=(0.28, 0.28, 0.3))
    sc.add(pyrender.Mesh.from_trimesh(tm, material=mat, smooth=False))
    eye = np.array([0.9, -1.25, 0.95]) * ext * 1.35
    cam = pyrender.PerspectiveCamera(yfov=np.radians(30))
    sc.add(cam, pose=look_at(eye, (0, 0, 0)))
    for d, i in (((1, -1, 2), 3.2), ((-1.5, -0.5, 1), 1.6), ((0.3, 1.5, 0.6), 1.2)):
        sc.add(pyrender.DirectionalLight(intensity=i), pose=look_at(np.array(d, float) * ext, (0, 0, 0)))
    r = pyrender.OffscreenRenderer(size, size)
    vendor = GL.glGetString(GL.GL_RENDERER).decode()
    assert "llvmpipe" in vendor.lower() or "softpipe" in vendor.lower(), f"not software GL: {vendor}"
    col, _ = r.render(sc)
    r.delete()
    from PIL import Image
    Image.fromarray(col).save(png)
    return vendor

if __name__ == "__main__":
    print(render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 900))
