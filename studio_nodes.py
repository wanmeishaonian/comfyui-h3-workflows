# -*- coding: utf-8 -*-
"""H3 Studio FSS - Goohai-style integrated panel backed by the verified FSS chain.

The panel UI is intentionally identical to ``MiniMax-H3 智能一体化(GH)``; the
backend produces the same ``MINIMAX_H3_TIMELINE_PLAN`` object that the
verified 719-frame / 4-step Finite Segment Sampling workflow consumes.
"""
from __future__ import annotations

import importlib.util
import json
import logging
import re
from pathlib import Path
from typing import Any

import folder_paths
from comfy_api.latest import ComfyExtension, io

NODE_ID = "MiniMaxH3IntegrationFSS"
NODE_DISPLAY = "MiniMax-H3 智能一体化(FSS)"

MAX_RESOLUTION = 16384
FPS = 24
ASPECTS = {
    "adaptive": None,
    "16:9": 16 / 9, "9:16": 9 / 16, "3:2": 3 / 2, "2:3": 2 / 3,
    "4:3": 4 / 3, "3:4": 3 / 4, "1:1": 1.0, "21:9": 21 / 9,
}
def _round32(value: float) -> int:
    return max(32, int(value / 32 + 0.5) * 32)


def calculate_canvas(aspect: str, megapixels: float):
    ratio = ASPECTS.get(aspect, ASPECTS["16:9"])
    if ratio is None:
        ratio = ASPECTS["16:9"]
    area = max(0.05, float(megapixels)) * 1024 * 1024
    width = _round32((area * ratio) ** 0.5)
    height = _round32((area / ratio) ** 0.5)
    if ratio == 1.0:
        height = width
    return min(MAX_RESOLUTION, width), min(MAX_RESOLUTION, height)


def _aligned_length(seconds: float) -> int:
    requested = max(5.0 / FPS, float(seconds)) * FPS
    n = max(0, round((requested - 5.0) / 17.0))
    return int(5 + 17 * n)


def _hidden_combo(name, options, default=None):
    return io.Combo.Input(name, options=options, default=default,
                          extra_dict={"hidden": True})


def _hidden_float(name, default, minimum, maximum, step, round_value=None):
    return io.Float.Input(name, default=default, min=minimum, max=maximum,
                          step=step, round=round_value,
                          extra_dict={"hidden": True})


def _hidden_int(name, default, minimum, maximum, step=1):
    return io.Int.Input(name, default=default, min=minimum, max=maximum,
                        step=step, extra_dict={"hidden": True})


def _hidden_boolean(name, default):
    return io.Boolean.Input(name, default=default, extra_dict={"hidden": True})


def _uploaded_media(name, tooltip=None):
    return io.String.Input(name, default="", optional=True, tooltip=tooltip,
                           extra_dict={"hidden": True})


def _coerce_int(value, default=0, minimum=None, maximum=None):
    if value is None or value == "" or value == "(none)":
        result = int(default)
    else:
        try:
            result = int(float(value))
        except (TypeError, ValueError):
            result = int(default)
    if minimum is not None:
        result = max(int(minimum), result)
    if maximum is not None:
        result = min(int(maximum), result)
    return result


def _restore_ui_state(gh_state_json, main_mode, prompt, media_values):
    if not gh_state_json or gh_state_json == "(none)":
        return main_mode, prompt, media_values
    try:
        state = json.loads(gh_state_json)
    except (TypeError, ValueError, json.JSONDecodeError):
        return main_mode, prompt, media_values
    if not isinstance(state, dict):
        return main_mode, prompt, media_values
    restored_mode = state.get("mode")
    if restored_mode in {"text_keyframes", "all_reference"}:
        main_mode = restored_mode
    prompts = state.get("prompts")
    if isinstance(prompts, dict) and isinstance(prompts.get(main_mode), str):
        prompt = prompts[main_mode]
    elif isinstance(state.get("prompt"), str):
        prompt = state["prompt"]
    serialized_media = state.get("media")
    if isinstance(serialized_media, list):
        restored = {}
        for item in serialized_media:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                continue
            slot, entry = item
            if slot not in media_values or not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if isinstance(name, str) and name and name != "(none)":
                restored[slot] = name
        media_values = {name: restored.get(name, "") for name in media_values}
    return main_mode, prompt, media_values


def _state_media(gh_state_json):
    if not gh_state_json or gh_state_json == "(none)":
        return {}
    try:
        state = json.loads(gh_state_json)
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}
    if not isinstance(state, dict):
        return {}
    items = state.get("media", [])
    result = {}
    for item in items if isinstance(items, list) else []:
        if isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[1], dict):
            result[item[0]] = item[1]
    return result


def _safe_name(value: Any):
    if not value or value == "(none)":
        return None
    name = str(value)
    if name in {".", ".."} or "/" in name or "\\" in name:
        return None
    return name


def _media_duration(name: str, kind: str):
    """Probe duration/audio without importing the server-bound director module."""
    try:
        import av
        root = folder_paths.get_input_directory()
        path = Path(root) / name
        if not path.exists():
            return 0.0, False
        duration, has_audio = 0.0, False
        with av.open(str(path)) as container:
            if container.duration is not None:
                duration = float(container.duration / av.time_base)
            for stream in container.streams:
                if stream.type == "audio":
                    has_audio = True
                if kind == "video" and stream.type == "video" and not duration:
                    if stream.duration is not None and stream.time_base:
                        duration = float(stream.duration * stream.time_base)
        return max(0.0, duration), has_audio
    except Exception as exc:
        logging.warning("H3 Studio FSS: media probe failed for %s: %s", name, exc)
        return 0.0, False


SECTION_KEYS = (
    "subject_definitions", "summary", "retention_analysis",
    "detailed_description", "overall_soundscape", "non_diegetic_music",
)
# Continuation sentence inserted at the head of segment 2. It carries no
# negation words (cfg=1) and states that the opening events are already done.
# R44-C: spatial assertions (kitchen / stairs / wooden door) removed; scene
# is delegated to the active scene description and reference materials.
CONTINUATION = (
    "This continues directly from the ending state of the previous segment. "
    "Preserve the same two people, their faces, clothes, rendering style, and the "
    "established action continuity. The current scene and environment must follow "
    "the active scene description and reference materials for this segment."
)


def _parse_sections(prompt: str):
    """Split the six-section prompt into an ordered {section: body} mapping."""
    lines = prompt.splitlines()
    heads = []
    for idx, line in enumerate(lines):
        key = line.strip().rstrip(":").lower()
        if key in SECTION_KEYS:
            heads.append((idx, key))
    sections = {}
    for order, (idx, key) in enumerate(heads):
        end = heads[order + 1][0] if order + 1 < len(heads) else len(lines)
        sections[key] = "\n".join(lines[idx + 1:end]).strip()
    return sections


def _build_chassis(sections: dict):
    """Global chassis: identity/scene/style/sound only, no full five-shot plot."""
    keep = ("subject_definitions", "retention_analysis",
            "overall_soundscape", "non_diegetic_music")
    parts = []
    for key in keep:
        body = sections.get(key, "").strip()
        if body and body.upper() != "N/A":
            parts.append(f"{key}:\n{body}")
    return "\n\n".join(parts)


def _split_detailed_into_two(detailed: str):
    """Split detailed_description on [Shot N] markers: shots 1-3 / shots 4-5."""
    matches = list(re.finditer(r"\[Shot\s*(\d+)\]", detailed, flags=re.IGNORECASE))
    if len(matches) < 2:
        return detailed, ""
    # Put shots 1-3 in segment 1, shots 4+ in segment 2 when five shots exist.
    cut_index = 3 if len(matches) >= 5 else len(matches) // 2
    cut = matches[cut_index].start()
    return detailed[:cut].strip(), detailed[cut:].strip()


def _make_segment_prompts(prompt: str):
    """Return (global_chassis, segment1_prompt, segment2_prompt)."""
    sections = _parse_sections(prompt)
    chassis = _build_chassis(sections)
    detailed = sections.get("detailed_description", "").strip()
    first, second = _split_detailed_into_two(detailed)
    if not second:
        # No usable shot split: keep the legacy single-prompt behavior.
        return prompt, "", ""
    seg1 = (chassis + "\n\n" + "detailed_description:\n" + first).strip()
    seg2 = (chassis + "\n\n" + CONTINUATION + "\n\n"
            + "detailed_description:\n" + second).strip()
    return chassis, seg1, seg2


def _split_segments(length: int, prompt1: str = "", prompt2: str = ""):
    n = (length - 5) // 17
    if n < 2:
        return {"count": 0, "mode": "timeline", "segments": [], "activeIndex": 0}
    n1 = n // 2
    first_end = 5 + 17 * n1
    overlap = 22
    second_start = max(5, first_end - overlap)
    if second_start >= length - 5:
        return {"count": 0, "mode": "timeline", "segments": [], "activeIndex": 0}
    return {
        "count": 2,
        "mode": "timeline",
        "segments": [
            {"startFrame": 0, "endFrame": first_end, "images": [], "audios": [], "prompt": prompt1},
            {"startFrame": second_start, "endFrame": length, "images": [], "audios": [], "prompt": prompt2},
        ],
        "activeIndex": 0,
    }


class MiniMaxH3IntegrationFSS(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        clip_options = folder_paths.get_filename_list("text_encoders")
        vae_options = folder_paths.get_filename_list("vae")
        return io.Schema(
            node_id=NODE_ID,
            display_name=NODE_DISPLAY,
            category="H3 Studio FSS",
            description="Goohai-style one-page H3 input panel backed by the verified finite-segment 30s workflow.",
            inputs=[
                _hidden_combo("main_mode", ["text_keyframes", "all_reference"], "all_reference"),
                io.Combo.Input(
                    "clip_name", options=clip_options,
                    default="qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
                    if "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors" in clip_options
                    else (clip_options[0] if clip_options else ""),
                ),
                io.Combo.Input(
                    "video_vae_name", options=vae_options,
                    default="minimax_h3_video_vae_int8_convrot.safetensors"
                    if "minimax_h3_video_vae_int8_convrot.safetensors" in vae_options
                    else (vae_options[0] if vae_options else ""),
                ),
                io.Combo.Input(
                    "audio_vae_name", options=vae_options,
                    default="minimax_h3_audio_vae_fp32.safetensors"
                    if "minimax_h3_audio_vae_fp32.safetensors" in vae_options
                    else (vae_options[0] if vae_options else ""),
                ),
                io.Combo.Input("aspect", options=list(ASPECTS), default="16:9"),
                io.Float.Input("megapixels", default=0.29, min=0.05, max=2.0, step=0.01, round=0.01),
                io.Int.Input("duration_seconds", default=30, min=2, max=150, step=1),
                io.String.Input("prompt", multiline=True, dynamic_prompts=True, default="",
                                extra_dict={"hidden": True}),
                _uploaded_media("first_frame"),
                _uploaded_media("last_frame"),
                _uploaded_media("hybrid_audio"),
                *[_uploaded_media(f"ref_image_{i}") for i in range(1, 10)],
                *[_uploaded_media(f"ref_video_{i}") for i in range(1, 4)],
                *[_uploaded_media(f"ref_audio_{i}") for i in range(1, 4)],
                _hidden_combo("task_type", ["auto", "t2va", "i2va", "l2va", "fl2va", "ref2va", "hybrid"], "auto"),
                _hidden_combo("audio_mode", ["native", "lock_source", "reference_only", "remix_source"], "native"),
                _hidden_float("audio_denoise_strength", 0.0, 0.0, 1.0, 0.01, 0.01),
                _hidden_int("drive_audio_ordinal", 1, 0, 6),
                _hidden_boolean("strict_prompt_tags", True),
                _hidden_combo("ref_image_size", ["match", "1.2x", "1.5x", "2x", "max"], "match"),
                io.String.Input("gh_state_json", default="", optional=True,
                                extra_dict={"hidden": True}),
                io.String.Input("prompt_override", display_name="Prompt", optional=True,
                                force_input=True,
                                tooltip="Optional upstream prompt; overrides the local prompt editor."),
            ],
            outputs=[
                io.Custom("MINIMAX_H3_FINITE_SEGMENT_PLAN").Output(display_name="Segment Plan"),
                io.String.Output(display_name="Prompt"),
                io.String.Output(display_name="Report"),
            ],
        )

    @classmethod
    def execute(cls, main_mode, aspect, megapixels, duration_seconds, clip_name,
                video_vae_name, audio_vae_name, prompt,
                first_frame="", last_frame="", hybrid_audio="",
                ref_image_1="", ref_image_2="", ref_image_3="", ref_image_4="",
                ref_image_5="", ref_image_6="", ref_image_7="", ref_image_8="", ref_image_9="",
                ref_video_1="", ref_video_2="", ref_video_3="",
                ref_audio_1="", ref_audio_2="", ref_audio_3="",
                task_type="auto", audio_mode="native", audio_denoise_strength=0.0,
                drive_audio_ordinal=1, strict_prompt_tags=True, ref_image_size="match",
                gh_state_json="", prompt_override=None):
        media_slots = [
            "first_frame", "last_frame", "hybrid_audio",
            *[f"ref_image_{i}" for i in range(1, 10)],
            *[f"ref_video_{i}" for i in range(1, 4)],
            *[f"ref_audio_{i}" for i in range(1, 4)],
        ]
        values = {
            "first_frame": first_frame, "last_frame": last_frame, "hybrid_audio": hybrid_audio,
            **{f"ref_image_{i}": locals()[f"ref_image_{i}"] for i in range(1, 10)},
            **{f"ref_video_{i}": locals()[f"ref_video_{i}"] for i in range(1, 4)},
            **{f"ref_audio_{i}": locals()[f"ref_audio_{i}"] for i in range(1, 4)},
        }
        main_mode, prompt, values = _restore_ui_state(gh_state_json, main_mode, prompt, values)
        if prompt_override is not None:
            prompt = str(prompt_override)
        prompt = str(prompt or "").strip()
        if not prompt:
            raise ValueError("H3 Studio FSS: prompt is empty. Enter the six-section prompt in the panel.")
        width, height = calculate_canvas(aspect, megapixels)
        length = _aligned_length(duration_seconds)

        state_media = _state_media(gh_state_json)
        video_clips = []
        for i in range(1, 4):
            name = _safe_name(values[f"ref_video_{i}"])
            if not name:
                continue
            duration, has_audio = _media_duration(name, "video")
            muted = bool(state_media.get(f"ref_video_{i}", {}).get("muted"))
            video_clips.append({
                "id": f"v{i}", "file": name, "name": name,
                "start": 0.0, "duration": min(max(1.0, duration), 15.0),
                "trimStart": 0.0,
                "hasAudio": bool(has_audio and not muted),
                "referenceMode": "edit",  # Round39-R: all ref videos use edit; first-clip hard-lock disabled
            })
        images = []
        image_slots = [f"ref_image_{i}" for i in range(1, 10)]
        if main_mode == "text_keyframes":
            image_slots = ["first_frame", "last_frame", *image_slots]
        for index, slot in enumerate(image_slots, 1):
            name = _safe_name(values.get(slot))
            if not name:
                continue
            images.append({"id": f"i{index}", "file": name})
        audios = []
        for i in range(1, 4):
            name = _safe_name(values[f"ref_audio_{i}"])
            if not name:
                continue
            duration, _ = _media_duration(name, "audio")
            audios.append({
                "id": f"a{i}", "file": name, "name": name,
                "start": 0.0, "duration": max(0.1, duration),
                "trimStart": 0.0, "mode": "reference",
            })

        # Layered prompt structure (Round31 ChatGPT final ruling):
        #   globalPrompt -> static chassis only (identity/scene/style/sound)
        #   segment.prompt -> per-segment plot, so the sampler never copies the
        #   full five-shot plot into both windows (the Round30 root cause).
        global_chassis, seg1_prompt, seg2_prompt = _make_segment_prompts(prompt)
        segmented = bool(seg1_prompt and seg2_prompt)
        timeline = {
            "version": 5, "fps": FPS,
            "globalPrompt": global_chassis if segmented else prompt,
            "selection": {"start": 0.0, "duration": length / FPS},
            "videoAudioEnabled": False,
            "videoClips": video_clips,
            "images": images,
            "audios": audios,
            "segmentConfig": _split_segments(length, seg1_prompt, seg2_prompt),
            "secondPass": False,
            "secondPassModel": "minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors",
            "secondPassHighSteps": 1,
        }
        plan = {
            "type": "MINIMAX_H3_TIMELINE_PLAN", "version": 1,
            "timeline": timeline, "width": int(width), "height": int(height),
            "generation_seconds": length / FPS, "length": int(length),
            "prompt_index": None, "segment_count": timeline["segmentConfig"]["count"],
        }
        seg_mode = "layered(seg1+seg2)" if segmented else "legacy(full globalPrompt)"
        report = (
            f"H3 Studio FSS panel | mode={main_mode} | {width}x{height} | {length} frames | "
            f"videos={len(video_clips)} images={len(images)} audios={len(audios)} | "
            f"segments={timeline['segmentConfig']['count']} | prompt={seg_mode} | "
            f"seg1={len(seg1_prompt)} chars seg2={len(seg2_prompt)} chars chassis={len(global_chassis)} chars"
        )
        logging.info(report)
        return io.NodeOutput(plan, prompt, report)


class H3StudioFSSExtension(ComfyExtension):
    async def get_node_list(self):
        return [MiniMaxH3IntegrationFSS]


async def comfy_entrypoint():
    return H3StudioFSSExtension()
