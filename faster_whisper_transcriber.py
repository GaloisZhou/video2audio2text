import os
import math

def format_timestamp(seconds):
    """Converts seconds to SRT timestamp format (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds_remainder = seconds % 60
    secs = int(seconds_remainder)
    millis = int((seconds_remainder - secs) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def format_timestamp_vtt(seconds):
    """Converts seconds to VTT timestamp format (HH:MM:SS.mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds_remainder = seconds % 60
    secs = int(seconds_remainder)
    millis = int((seconds_remainder - secs) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

def _detect_cantonese(text):
    """
    使用简单启发式判断文本是否更像粤语（含常见粤语口语词）
    """
    cantonese_markers = {
        "嘅", "咗", "佢", "冇", "啲", "嚟", "嗰", "嗰啲", "咁", "喺", "呢", "唔", "喺度", "哋", "噉", "嗱", "啱",
        "咪", "吓", "啦", "喇", "咩", "吖", "佬", "冧", "掂", "揾", "畀", "乜", "嚫", "揸", "嗌", "埋嚟"
    }
    count = sum(text.count(w) for w in cantonese_markers)
    # 如果粤语标记词频率较高，则认为是粤语
    return count >= 2

def transcribe_with_faster_whisper(
    audio_path,
    model_name="base",
    output_format="srt",
    language=None,              # None=auto, "zh"=中文, "yue"=粤语, "en"=英语
    script="auto",              # "auto"|"simplified"|"traditional"
    initial_prompt=None         # 例如: "请以简体中文转写所有内容。"
):
    """
    使用 faster-whisper 进行语音转文字。
    
    Args:
        audio_path (str): 音频文件路径
        model_name (str): 模型名称 (tiny, base, small, medium, large-v2)
        output_format (str): 输出格式 (srt, vtt, txt, json)
        
    Returns:
        str: 生成的文件路径，失败返回 None
    """
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        print(f"Error importing faster-whisper: {e}")
        return None

    if not os.path.exists(audio_path):
        print(f"Error: Audio file not found: {audio_path}")
        return None

    print(f"Loading faster-whisper model '{model_name}'... (auto-downloading if needed)")
    
    try:
        # 默认使用 CPU 和 int8 量化，速度快且省内存
        # 如果是 M1/M2/M3 Mac，CTranslate2 可能不支持 GPU 加速 (CUDA)，但 CPU 性能已经很好了。
        # 也可以尝试 device="auto"。
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    except Exception as e:
        print(f"Error loading model: {e}")
        return None

    print(f"Transcribing {audio_path}...")
    try:
        segments, info = model.transcribe(
            audio_path,
            beam_size=5,
            language=language,       # 如果传入 None 则自动检测
            task="transcribe",       # 强制转写，不做翻译
            vad_filter=True,         # 启用 VAD 过滤，提升中文稳定性
            initial_prompt=initial_prompt,
            temperature=0.0          # 更确定性的输出，减少掺杂
        )
        # 收集到列表，便于后续语言与文本处理
        segments_list = list(segments)
        detected_lang = getattr(info, "language", None)
        if detected_lang:
            print(f"Detected language: {detected_lang}")
        else:
            print("Detected language: unknown")
        
        # segments 是一个生成器，只有迭代它时才会真正开始转录
        # 我们需要根据输出格式来收集结果
        
        output_dir = os.path.dirname(audio_path)
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}.{output_format}")

        # 简繁转换器（若可用）
        opencc_s2t = opencc_t2s = None
        try:
            from opencc import OpenCC
            opencc_s2t = OpenCC("s2t.json")  # 简体到繁体
            opencc_t2s = OpenCC("t2s.json")  # 繁体到简体
        except Exception:
            pass

        # 根据语言与启发式决定目标脚本
        # - en: 直接输出英文
        # - zh: 如果更像粤语 -> 转繁体；否则 -> 转简体
        # - 其他语言: 原样输出
        def convert_text(text):
            # 如果用户强制指定脚本，优先遵循
            if script == "simplified" and opencc_t2s:
                text = opencc_t2s.convert(text)
            elif script == "traditional" and opencc_s2t:
                text = opencc_s2t.convert(text)

            # 如果用户强制指定语言
            if language == "en":
                return text
            if language in ("zh", "yue"):
                if language == "yue" and opencc_s2t:
                    return opencc_s2t.convert(text)
                # zh 的情况下按简体优先
                if opencc_t2s:
                    return opencc_t2s.convert(text)
                return text

            # 未强制语言时，依据检测与启发式
            if detected_lang == "en":
                return text
            if detected_lang == "zh":
                is_cantonese = _detect_cantonese(text)
                if is_cantonese and opencc_s2t:
                    return opencc_s2t.convert(text)
                if not is_cantonese and opencc_t2s:
                    return opencc_t2s.convert(text)
                return text
            # 某些环境可能返回 'yue'（粤语），优先转繁体
            if detected_lang == "yue" and opencc_s2t:
                return opencc_s2t.convert(text)
            return text

        with open(output_file, "w", encoding="utf-8") as f:
            if output_format == "srt":
                for i, segment in enumerate(segments_list, start=1):
                    start_time = format_timestamp(segment.start)
                    end_time = format_timestamp(segment.end)
                    text = convert_text(segment.text.strip())
                    f.write(f"{i}\n{start_time} --> {end_time}\n{text}\n\n")
                    # 打印进度 (可选)
                    # print(f"[{start_time} --> {end_time}] {text}")
                    
            elif output_format == "vtt":
                f.write("WEBVTT\n\n")
                for segment in segments_list:
                    start_time = format_timestamp_vtt(segment.start)
                    end_time = format_timestamp_vtt(segment.end)
                    text = convert_text(segment.text.strip())
                    f.write(f"{start_time} --> {end_time}\n{text}\n\n")
                    
            elif output_format == "txt":
                for segment in segments_list:
                    f.write(convert_text(segment.text.strip()) + "\n")
                    
            elif output_format == "json":
                import json
                results = []
                for segment in segments_list:
                    results.append({
                        "start": segment.start,
                        "end": segment.end,
                        "text": convert_text(segment.text.strip())
                    })
                json.dump(results, f, ensure_ascii=False, indent=2)
            
            else:
                print(f"Unsupported format: {output_format}")
                return None

        print(f"Subtitle saved to {output_file}")
        return output_file

    except Exception as e:
        print(f"Error during transcription: {e}")
        return None
