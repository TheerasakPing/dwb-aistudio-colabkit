"""Colab RelayVSR x2 workflow for the Kit's native 24 fps takes."""
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

RECIPE = "relayvsr-x2-native-fps-v1"
MODEL = "relayvsr_x2_lightx2v_int8_convrot.safetensors"
VAE = "relayvsr_flash_vae_x2_fp32.safetensors"
BASE = "https://huggingface.co/Comfy-Org/RelayVSR/resolve/202c35eb0a5bb64b7017d5a09ea9acea87b7a081/"
WEIGHTS = [(p, BASE+p, sha, size) for p,sha,size in (
    ("diffusion_models/"+MODEL, "240e75e0c17cf2845d559b25254a230ff7458f81449d7a8c5e7e3fb8275c7b3c", 5163295248),
    ("vae/"+VAE, "b5bb0339acb5b52545911ea29a51b4c5b805776a779222b5a14591571f42e21c", 127759464))]


def workflow(name, start, count, keep, fps, prefix):
    nodes = {}
    def node(key, kind, **inputs):
        nodes[key] = dict(class_type=kind, inputs=inputs)
        return [key, 0]
    images = node("frames", "VHS_LoadVideo", video=name, force_rate=0, custom_width=0,
                  custom_height=0, frame_load_cap=count, skip_first_frames=start, select_every_nth=1)
    model = node("model","UNETLoader",unet_name=MODEL,weight_dtype="default")
    vae = node("decoder","VAELoader",vae_name=VAE)
    cond = node("conditioning","RelayVSRConditioning",model=model,images=images)
    latent = node("sample","KSampler",model=model,positive=cond,negative=cond,latent_image=["conditioning",1],
                  steps=1,cfg=1.0,sampler_name="euler",scheduler="simple",seed=42,denoise=1.0)
    up = node("decode","VSRDecode",samples=latent,vae=vae,images=images,detail=1.0)
    if keep < count:
        up = node("keep","ImageFromBatch",image=up,batch_index=0,length=keep)
    node("movie","VHS_VideoCombine",images=up,frame_rate=float(fps),loop_count=0,filename_prefix=prefix,
         format="video/h264-mp4",pix_fmt="yuv420p",crf=14,save_metadata=False,
         trim_to_audio=False,pingpong=False,save_output=True)
    return nodes


def info(path):
    result = subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
        "stream=width,height,nb_frames,avg_frame_rate","-of","json",str(path)])
    v = json.loads(result)["streams"][0]
    return v["width"], v["height"], int(v["nb_frames"]), Fraction(v["avg_frame_rate"])


def upscale(job, box, comfy, run_graph, report):
    key = job["id"]
    source = comfy/"input"/("kit_"+key+".mp4")
    target = comfy/"output"/("kit_"+key+"_2x.mp4")
    try:
        shutil.copyfile(box/"source.mp4", source)
        w,h,total,fps = info(source)
        if total < 1 or fps != 24:
            raise ValueError("ต้องใช้เทคต้นฉบับ 24 fps ของ Kit")
        with tempfile.TemporaryDirectory(dir=comfy/"output") as tmp:
            work = Path(tmp)
            parts = []
            start = 0
            while start < total:
                count = min(31, total-start)
                keep = count if start+count == total else count-1
                report(f"กำลังอัปสเกล {job['shot']} · เฟรม {start+1}–{start+keep}/{total}")
                prefix = f"kit_{key}_{start:05d}"
                part = run_graph(workflow(source.name,start,count,keep,fps,prefix),prefix)
                name = f"{start}.mp4"
                part.replace(work/name)
                if info(work/name) != (w*2,h*2,keep,fps):
                    raise ValueError("ขนาดหรือจำนวนเฟรมของชิ้นงาน 2× ไม่ตรงต้นฉบับ")
                parts.append(f"file '{name}'\n")
                start += keep
            (work/"parts.txt").write_text("".join(parts),encoding="ascii")
            subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-f","concat","-safe","1","-i","parts.txt",
                "-i",str(source.resolve()),"-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart",
                str(target.resolve())],cwd=work,check=True)
            # MP4 concat timestamps can round at segment boundaries. Validate nominal fps and frame count.
            ow,oh,n,rate = info(target)
            if (ow,oh,n) != (2*w,2*h,total) or abs(rate-fps) > .01:
                raise ValueError("ตรวจเฟรมของคลิป 2× ไม่ผ่าน")
            return target
    finally:
        source.unlink(missing_ok=True)
