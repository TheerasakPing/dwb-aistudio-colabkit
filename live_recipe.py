"""DWB Kit's RedCraft graph and pinned public dependencies. Uses only the standard library."""
import hashlib
import math
from pathlib import Path
import re

RECIPE = "redcraft_redmix_8-native-v1"
FPS = 24
ASPECTS = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1)}
ASSET_PATH = re.compile(r"assets/[a-f0-9]{64}\.png")
CORE = "https://huggingface.co/Comfy-Org/MiniMax-H3/resolve/e5eb578a89295337b8ff433a035929ce0279e0b6/"
CHECKPOINT = "redcraftMinimaxH3REDMIX_h3A2AREDMinimax.safetensors"
ENCODER = "qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors"
VIDEO_VAE = "minimax_h3_video_vae_fp16.safetensors"
AUDIO_VAE = "minimax_h3_audio_vae_fp32.safetensors"
# (relative Comfy model path, upstream URL, SHA-256, bytes)
WEIGHTS = [
    ("diffusion_models/"+CHECKPOINT, "https://huggingface.co/jasperz111/redcraft-minimax-h3-a2a-redmix/resolve/2683d51a7ab645bbc2098d551dd52069c0b73c32/"+CHECKPOINT,
     "fc99ff051283ee05f29b1ebcb14e0d7b36c03e93512ac5479411cdfa2e284122", 20970384488),
    ("text_encoders/"+ENCODER, "https://huggingface.co/sakamakismile/Qwen3-VL-32B-Heretic-MiniMax-H3-NVFP4/resolve/2814607c9e6034e2cf2c76da82f996d179567551/"+ENCODER,
     "a166c7bbbe66a22065159e478335fee4a633c4a3e3bb34c8e8ac4cc91bf4996f", 15683129587),
    ("vae/"+VIDEO_VAE, CORE+"vae/"+VIDEO_VAE, "7c1f131492e7eddacaac9069a61b81bdd39de5cc96561e677c5eab1cdce5e522", 5207808496),
    ("vae/"+AUDIO_VAE, CORE+"vae/"+AUDIO_VAE, "8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48", 605254808),
]


def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4*1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def media_paths(raw):
    refs = raw["references"]
    if not isinstance(refs, list) or [r["picture"] for r in refs] != list(range(1, len(refs)+1)):
        raise ValueError("Invalid reference order")
    paths = [r["image"] for r in refs]
    if raw["first_frame"]:
        paths.append(raw["first_frame"])
    if not paths or not all(isinstance(p, str) and ASSET_PATH.fullmatch(p) for p in paths):
        raise ValueError("Invalid shot image")
    return list(dict.fromkeys(paths))


def geometry(raw):
    w, h = ASPECTS[raw["aspect_ratio"]]
    seconds = raw["seconds"]
    if type(seconds) is not int or not 4 <= seconds <= 15:
        raise ValueError("Expected 4–15 seconds")
    scale = math.sqrt(.9 * 1024**2 / (w*h))
    frames = seconds*FPS
    return round(w*scale/32)*32, round(h*scale/32)*32, frames+(5-frames)%17


def make_graph(raw, seed, job_id):
    media_paths(raw)
    if not re.fullmatch("[0-9a-f]{32}", job_id) or type(seed) is not int or not 0 <= seed < 2**63:
        raise ValueError("Invalid job identity")
    w,h,frames = geometry(raw)
    nodes = {}

    def add(name, kind, **inputs):
        nodes[name] = {"class_type": kind, "inputs": inputs}
        return [name, 0]

    model = add("checkpoint", "UNETLoader", unet_name=CHECKPOINT, weight_dtype="default")
    attention = add("attention", "ModelAttentionBackend", model=model, attention="comfy kitchen attention")
    shifted = add("shift", "MiniMaxH3SigmaShift", model=attention, shift_video=12.0, shift_audio=3.0)
    clip = add("encoder", "CLIPLoader", clip_name=ENCODER, type="minimax", device="default")
    vae = add("video_vae", "VAELoader", vae_name=VIDEO_VAE)
    av = add("audio_vae", "VAELoader", vae_name=AUDIO_VAE)
    inputs = dict(clip=clip, prompt=raw["prompt"], width=w, height=h, length=frames, vae=vae)
    first = raw["first_frame"]
    if first:
        opening = add("opening", "LoadImage", image=Path(first).name)
    if raw["references"]:
        inputs.update(audio_vae=av, ref_image_size="match")
        for i,r in enumerate(raw["references"]):
            inputs[f"ref_images.ref_image_{i}"] = add(f"picture{i+1}", "LoadImage", image=Path(r["image"]).name)
        positive = add("condition", "MiniMaxH3ReferenceToVideo", **inputs)
        if first:
            positive = add("keyframe", "MiniMaxH3AddGuide", positive=positive, latent=["condition",1],
                           frame_idx=0, vae=vae, image=opening)
    else:
        positive = add("condition", "MiniMaxH3ImageToVideo", first_frame=opening, **inputs)
    guide = add("guider", "BasicGuider", model=shifted, conditioning=positive)
    noise = add("noise", "RandomNoise", noise_seed=seed)
    sampler = add("sampler", "KSamplerSelect", sampler_name="euler")
    sigmas = add("schedule", "BasicScheduler", model=shifted, scheduler="simple", steps=8, denoise=1.0)
    latent = add("sample", "SamplerCustomAdvanced", noise=noise, guider=guide, sampler=sampler, sigmas=sigmas,
                 latent_image=["condition",1])
    images = add("frames", "VAEDecode", vae=vae, samples=latent)
    audio = add("sound", "VAEDecodeAudio", vae=av, samples=latent)
    add("movie", "VHS_VideoCombine", images=images, audio=audio, frame_rate=FPS, loop_count=0,
        filename_prefix="kit_"+job_id, format="video/h264-mp4", pix_fmt="yuv420p", crf=9,
        save_metadata=False, trim_to_audio=False, pingpong=False, save_output=True)
    return nodes
