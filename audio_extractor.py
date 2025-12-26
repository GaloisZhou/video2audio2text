import os
from moviepy import VideoFileClip

def extract_audio(video_path, output_path=None, output_format="mp3"):
    """
    从视频中提取音频。
    
    Args:
        video_path (str): 视频文件路径
        output_path (str, optional): 输出音频路径。默认为视频同名文件。
        output_format (str, optional): 音频格式 (mp3, wav)。默认为 mp3。
        
    Returns:
        str: 输出文件路径，如果失败则返回 None
    """
    if not os.path.exists(video_path):
        print(f"Error: Video file not found: {video_path}")
        return None

    if output_format not in {"mp3", "wav"}:
        output_format = "mp3"
    if output_path is None:
        base_name = os.path.splitext(video_path)[0]
        output_path = f"{base_name}.{output_format}"
    
    try:
        # 使用 with 语句确保资源释放
        with VideoFileClip(video_path) as video:
            audio = video.audio
            if audio is None:
                print(f"Warning: No audio track found in {video_path}")
                return None
            
            print(f"Extracting audio to {output_path}...")
            try:
                if output_format == "mp3":
                    audio.write_audiofile(output_path, codec="libmp3lame", logger='bar')
                elif output_format == "wav":
                    audio.write_audiofile(output_path, codec="pcm_s16le", logger='bar')
                else:
                    audio.write_audiofile(output_path, logger='bar')
                return output_path
            except Exception as e:
                print(f"Primary export failed: {e}. Fallback to WAV.")
                base_root = os.path.splitext(output_path)[0]
                alt_path = f"{base_root}.wav"
                try:
                    audio.write_audiofile(alt_path, codec="pcm_s16le", logger='bar')
                    return alt_path
                except Exception as e2:
                    print(f"Fallback export failed: {e2}")
                    return None
    except Exception as e:
        print(f"Error extracting audio from {video_path}: {e}")
        return None

if __name__ == "__main__":
    # 简单的测试代码
    import sys
    if len(sys.argv) > 1:
        extract_audio(sys.argv[1])
    else:
        print("Usage: python audio_extractor.py <video_file>")
