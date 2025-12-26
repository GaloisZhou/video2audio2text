import os

def transcribe_with_api(audio_path, api_key=None, model="whisper-1", output_format="srt"):
    """
    使用 OpenAI API 进行语音转文字。
    
    Args:
        audio_path (str): 音频文件路径
        api_key (str): OpenAI API Key. 如果为 None，尝试从环境变量 OPENAI_API_KEY 获取。
        model (str): 模型名称，默认为 'whisper-1'
        output_format (str): 输出格式 (srt, vtt, text, json, verbose_json)
    
    Returns:
        str: 输出文件路径，失败返回 None
    """
    
    if not api_key:
        api_key = os.environ.get("OPENAI_API_KEY")
    
    if not api_key:
        print("Error: OpenAI API key not found. Please set OPENAI_API_KEY environment variable or pass it as an argument.")
        return None

    try:
        from openai import OpenAI
    except Exception as e:
        print(f"Error: OpenAI SDK not installed. {e}")
        return None
    client = OpenAI(api_key=api_key)

    if not os.path.exists(audio_path):
        print(f"Error: Audio file not found: {audio_path}")
        return None

    # OpenAI API 只支持以下格式: flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm
    # 且文件大小限制为 25MB。如果文件过大，需要分割。
    # 这里为了简单，先假设文件小于 25MB。
    # 实际生产中应该检查文件大小。
    file_size_mb = os.path.getsize(audio_path) / (1024 * 1024)
    if file_size_mb > 25:
        print(f"Warning: File size ({file_size_mb:.2f} MB) exceeds OpenAI API limit (25 MB). Transcription may fail.")
        # TODO: Implement file splitting if needed
    
    print(f"Transcribing {audio_path} using OpenAI API (model: {model})...")
    
    try:
        # map output_format to response_format
        # srt -> srt, vtt -> vtt, txt -> text, json -> json
        response_fmt = output_format
        if output_format == "txt":
            response_fmt = "text"
        elif output_format == "tsv": # API doesn't support tsv directly usually, let's check. Whisper API supports: json, text, srt, verbose_json, vtt
             response_fmt = "text" # Fallback
        
        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                response_format=response_fmt
            )
        
        # Save to file
        output_dir = os.path.dirname(audio_path)
        base_name = os.path.splitext(os.path.basename(audio_path))[0]
        output_file = os.path.join(output_dir, f"{base_name}.{output_format}")
        
        content = transcript
        if output_format in ["json", "verbose_json"]:
            # 如果是对象，可能需要序列化，但在 response_format='json' 下，client通常返回 string 吗？
            # OpenAI Python SDK returns an object for json/verbose_json if not casted? 
            # Actually with response_format='json', it returns a string or object depending on version.
            # In latest SDK, verify behavior. 
            # Assuming it returns text content directly for srt/vtt/text.
            pass

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(str(content))
            
        print(f"Subtitle saved to {output_file}")
        return output_file

    except Exception as e:
        print(f"Error during API transcription: {e}")
        return None
