import os
import warnings

def generate_subtitle(audio_path, model_name="base", output_format="srt"):
    """
    使用 OpenAI Whisper 将音频转录为字幕文件。
    
    Args:
        audio_path (str): 音频文件路径
        model_name (str): Whisper 模型名称 (tiny, base, small, medium, large)
        output_format (str): 输出格式 (srt, txt, vtt, tsv, json)
        
    Returns:
        str: 生成的字幕文件路径，失败返回 None
    """
    try:
        import whisper
        from whisper.utils import get_writer
    except ImportError as e:
        print("\n" + "="*50)
        print("ERROR: openai-whisper module not found or dependencies missing.")
        print(f"Details: {e}")
        print("To use the subtitle generation feature, please install openai-whisper:")
        print("  pip install openai-whisper")
        print("Note: You may also need to install ffmpeg on your system.")
        print("="*50 + "\n")
        return None
    except Exception as e:
        print(f"Error importing whisper: {e}")
        return None

    if not os.path.exists(audio_path):
        print(f"Error: Audio file not found: {audio_path}")
        return None

    print(f"Loading Whisper model '{model_name}'... (this may take a while for the first time)")
    try:
        # 忽略 FP16 警告（如果在 CPU 上运行）
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="FP16 is not supported on CPU")
            model = whisper.load_model(model_name)
    except Exception as e:
        print(f"Error loading model: {e}")
        return None

    print(f"Transcribing {audio_path}...")
    try:
        # transcribe 方法有很多参数，这里使用默认值
        # fp16=False 可以在 CPU 上强制使用 FP32，避免警告
        result = model.transcribe(audio_path, fp16=False)
    except Exception as e:
        print(f"Error during transcription: {e}")
        return None

    output_dir = os.path.dirname(audio_path)
    
    try:
        writer = get_writer(output_format, output_dir)
        writer(result, audio_path)
        
        # 构造预期的输出文件名
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}.{output_format}")
        
        print(f"Subtitle saved to {output_file}")
        return output_file
    except Exception as e:
        print(f"Error saving subtitle: {e}")
        return None

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        generate_subtitle(sys.argv[1])
    else:
        print("Usage: python subtitle_generator.py <audio_file>")
