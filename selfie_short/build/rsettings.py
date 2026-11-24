import bpy
def fast(scn, w=720, h=1280, samples=16):
    scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'
    scn.cycles.samples = samples; scn.cycles.use_adaptive_sampling = True; scn.cycles.adaptive_threshold = 0.05
    scn.cycles.use_denoising = True; scn.cycles.denoiser = 'OPENIMAGEDENOISE'
    scn.cycles.max_bounces = 4; scn.cycles.diffuse_bounces = 2; scn.cycles.glossy_bounces = 2
    scn.cycles.transmission_bounces = 4; scn.cycles.transparent_max_bounces = 6; scn.cycles.volume_bounces = 0
    scn.cycles.caustics_reflective = False; scn.cycles.caustics_refractive = False
    scn.cycles.blur_glossy = 1.0
    scn.render.use_motion_blur = False
    scn.render.resolution_x, scn.render.resolution_y = w, h; scn.render.resolution_percentage = 100
    scn.render.fps = 30
    scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'
    scn.render.use_persistent_data = True
    scn.cycles.texture_limit_render = '2048'
