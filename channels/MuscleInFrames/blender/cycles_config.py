import os
import bpy


def configure():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    backend = os.getenv('BACKEND', 'CUDA')
    if backend == 'CPU':
        scene.cycles.device = 'CPU'
        print('CYCLES CPU', bpy.app.version_string, flush=True)
        return scene
    prefs.compute_device_type = backend
    prefs.refresh_devices()
    enabled = []
    for device in prefs.devices:
        device.use = device.type == backend and 'RTX 4080' in device.name
        if device.use:
            enabled.append(device.name)
    if not enabled:
        raise RuntimeError(f'{backend} unavailable: {[(d.type,d.name) for d in prefs.devices]}')
    scene.cycles.device = 'GPU'
    print('GPU ONLY', backend, enabled, flush=True)
    return scene


if __name__ == '__main__':
    scene = configure()
    scene.render.resolution_percentage = 15
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    bpy.ops.render.render()
    print('GPU RENDER OK', flush=True)
