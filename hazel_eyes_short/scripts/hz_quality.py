"""hazel_eyes_short - Solo asked for HIGHER QUALITY than the earlier Shorts. What is raised (vs one_in_a_million /
six_million: 540x960 Cycles 14-20 spp, max 4 bounces, upscaled):
  - rendered natively at 1080x1920 (no upscale)
  - 64 samples (adaptive, noise threshold 0.01) + OpenImageDenoise with albedo/normal passes at high quality
  - light bounces 4 -> 8 (diffuse 4, glossy 4, transparent 16 for the hair cards)
  - filter width 1.2 px (crisper, no aliasing at 1080p); cubic texture filtering; heroes: render subdivision + skin SSS
  - softer sun (larger angle) and a stronger sky fill, so shadows are less harsh
No motion blur, AgX Medium High Contrast as before."""
import bpy, math


def raise_quality(sc, samples=None):
    cy = sc.cycles
    if samples: cy.samples = samples
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'ACCURATE'
    try: cy.denoising_quality = 'HIGH'
    except Exception: pass
    cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 4
    cy.transparent_max_bounces = 16; cy.blur_glossy = 0.5
    cy.filter_width = 1.2
    sc.render.use_motion_blur = False
    sc.render.film_transparent = False
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': o.data.angle = math.radians(2.5)
