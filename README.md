# AP音乐播放器

一个使用Python制作的音乐播放器，具有以下功能：

- 支持播放MP3、WAV、FLAC、OGG、M4A等常见音频格式
- 字幕显示功能，支持JSON和简单文本格式的字幕文件
- 动态可视化效果，包括粒子动画和音频波形模拟
- 播放列表管理，可以添加、删除歌曲
- 进度条控制，支持快进快退
- 音量调节
- 上一首/下一首切换
- 简洁美观的界面设计

## 安装说明

### 所需依赖

- Python 3.6 或更高版本
- pygame
- Pillow (PIL)
- tkinter (大多数Python安装已包含)

### 安装依赖

在命令行中运行以下命令安装所需的依赖：

```bash
pip install pygame pillow
```

## 使用方法

1. 确保已安装所有依赖
2. 运行主程序：

```bash
python music_player.py
```

3. 使用说明：
   - 点击"添加音乐"按钮添加音频文件
   - 双击播放列表中的歌曲开始播放
   - 点击"加载字幕"按钮加载JSON或TXT格式的字幕文件
   - 使用进度条可以快进快退
   - 使用音量滑块调节音量

## 字幕文件格式

### JSON格式

创建一个JSON文件，格式如下：

```json
{
    "10": "这是10秒时显示的字幕",
    "15": "这是15秒时显示的字幕",
    "20": "这是20秒时显示的字幕"
}
```

键是时间（秒），值是要显示的字幕内容。

### 文本格式

创建一个TXT文件，每行一个字幕，格式如下：

```
[00:10] 这是10秒时显示的字幕
[00:15] 这是15秒时显示的字幕
[00:20] 这是20秒时显示的字幕
```

## 注意事项

- 请确保您的音频文件格式受支持
- 字幕文件的编码应为UTF-8，以确保中文正常显示
- 如果遇到播放问题，请检查文件路径是否包含非ASCII字符
- 动画效果在不同计算机上的性能可能有所差异

## 示例

程序文件夹中包含一个`示例字幕.json`文件，您可以用它来测试字幕功能。





## AP Music Player

  A music player built with Python, featuring the following functionalities:

- Supports playback of common audio formats including MP3, WAV, FLAC, OGG, and M4A

- Subtitle display function, supporting both JSON and plain text subtitle formats

- Dynamic visualization effects, including particle animations and audio waveform simulation

- Playlist management with options to add or remove songs

- Progress bar control for seeking forward/backward

- Volume adjustment

- Previous/Next track switching

- Clean and aesthetically pleasing interface design
  
  Installation Instructions
  
  Dependencies Required

- Python 3.6 or higher

- pygame

- Pillow (PIL)

- tkinter (included in most Python installations)
  
  Installing Dependencies
  
  Run the following command in your terminal to install required dependencies:
  
  1 pip install pygame pillow
  
  Usage Guide
1. Ensure all dependencies are installed

2. Run the main program:
   
   1 python music_player.py

3. Usage instructions:
   
   - Click the "Add Music" button to add audio files
   - Double-click a song in the playlist to start playback
   - Click the "Load Subtitles" button to load subtitle files in JSON or TXT format
   - Use the progress bar to seek forward or backward
   - Adjust volume using the volume slider
   
   Subtitle File Formats
   
   JSON Format
   
   Create a JSON file with the following structure:
   
   1 {
   2     "10": "Subtitle displayed at 10 seconds",
   3     "15": "Subtitle displayed at 15 seconds",
   4     "20": "Subtitle displayed at 20 seconds"
   5 }
   
   Keys represent time in seconds; values are the subtitle content to be displayed.
   
   Text Format
   
   Create a TXT file with one subtitle per line, formatted as follows:
   
   1 [00:10] Subtitle displayed at 10 seconds
   2 [00:15] Subtitle displayed at 15 seconds
   3 [00:20] Subtitle displayed at 20 seconds
   
   Notes
- Ensure your audio files are in supported formats
- Subtitle files should be encoded in UTF-8 to ensure proper Chinese character display
- If playback issues occur, check whether file paths contain non-ASCII characters
- Animation performance may vary across different computers