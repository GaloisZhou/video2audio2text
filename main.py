import argparse
import os
import sys
from audio_extractor import extract_audio
# from subtitle_generator import generate_subtitle # Deprecated in favor of faster-whisper
from faster_whisper_transcriber import transcribe_with_faster_whisper
from api_transcriber import transcribe_with_api

def main():
    parser = argparse.ArgumentParser(description="Extract audio and generate subtitles from video files.")
    parser.add_argument("input_file", help="Path to the input video file")
    parser.add_argument("--audio-only", action="store_true", help="Only extract audio, do not generate subtitles")
    parser.add_argument("--model", default="base", choices=["tiny", "base", "small", "medium", "large"], help="Whisper model to use (default: base)")
    parser.add_argument("--format", default="srt", choices=["srt", "txt", "vtt", "tsv", "json"], help="Output subtitle format (default: srt)")
    parser.add_argument("--api-key", help="OpenAI API Key (optional). If provided, will use OpenAI API for transcription if local Whisper fails.")
    parser.add_argument("--language", default="auto", choices=["auto", "zh", "yue", "en"], help="Force language: zh (中文), yue (粤语), en (English). Default: auto")
    parser.add_argument("--script", default="auto", choices=["auto", "simplified", "traditional"], help="Force output script: simplified or traditional. Default: auto")
    parser.add_argument("--initial-prompt", help="Optional initial prompt to bias transcription (e.g., '请以简体中文转写所有内容。').")
    
    args = parser.parse_args()
    
    input_path = args.input_file
    if not os.path.exists(input_path):
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)
        
    print(f"Processing: {input_path}")
    
    # 检查输入是否已经是音频文件
    audio_extensions = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac', '.wma'}
    _, ext = os.path.splitext(input_path)
    is_audio_file = ext.lower() in audio_extensions

    if is_audio_file:
        print("Input detected as audio file. Skipping extraction.")
        audio_path = input_path
    else:
        # Step 1: Extract Audio
        # 音频通常提取为 mp3 或 wav。Whisper 支持多种格式。
        # 为了效率，我们可以提取为 mp3 (体积小) 或 wav (无损)。
        audio_path = extract_audio(input_path, output_format="mp3")
        
        if not audio_path:
            print("Failed to extract audio. Aborting.")
            sys.exit(1)
            
        print(f"Audio extracted successfully: {audio_path}")
    
    # Step 2: Generate Subtitles
    if not args.audio_only:
        print("-" * 30)
        print(f"Generating subtitles using model '{args.model}'...")
        
        # Try local Whisper first (faster-whisper)
        # subtitle_path = generate_subtitle(audio_path, model_name=args.model, output_format=args.format)
        forced_lang = None if args.language == "auto" else args.language
        subtitle_path = transcribe_with_faster_whisper(
            audio_path,
            model_name=args.model,
            output_format=args.format,
            language=forced_lang,
            script=args.script,
            initial_prompt=args.initial_prompt
        )
        
        # If local failed, try API if key is available
        if not subtitle_path:
            api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
            if api_key:
                print("\nLocal Whisper failed or not available. Attempting to use OpenAI API...")
                subtitle_path = transcribe_with_api(audio_path, api_key=api_key, model="whisper-1", output_format=args.format)
            else:
                print("\nTip: You can use OpenAI API as a fallback by providing --api-key or setting OPENAI_API_KEY environment variable.")

        if subtitle_path:
            print(f"Success! Subtitle file created: {subtitle_path}")
        else:
            print("Subtitle generation failed. Please check the logs above.")
            # 即使字幕失败，音频提取也算成功了部分功能
            
    print("Done.")

if __name__ == "__main__":
    main()
