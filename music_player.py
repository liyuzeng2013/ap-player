import pygame
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import random
import threading
import time
from tkinter import font
from PIL import Image, ImageTk
import json
from pygame import gfxdraw
import urllib.request
import re
import io
from music_search import MusicSearch

class MusicPlayer:
    def __init__(self, root):
        self.root = root
        self.root.title("AP音乐播放器")
        self.root.geometry("900x650")  # 稍微增大窗口
        self.root.configure(bg="#282828")  # 更传统的深色背景
        self.root.resizable(True, True)
        
        # 初始化pygame
        pygame.init()
        pygame.mixer.init()
        
        # 播放器状态
        self.current_song = None
        self.playlist = []
        self.is_playing = False
        self.is_paused = False
        self.current_time = 0
        self.subtitles = {}
        self.subtitle_file = None
        self.animation_running = False
        self.last_volume = 0.7
        self.volume = 0.7
        self.current_song_duration = 0  # 缓存当前歌曲时长
        
        # 音乐搜索功能
        self.music_search = MusicSearch()
        self.search_results = []
        self.current_search_platform = 'netease'
        self.search_window = None
        
        # 新增高级功能状态
        self.is_seeking = False  # 标记是否正在拖动进度条
        self.play_mode = "顺序"  # 播放模式：顺序、随机、单曲循环
        self.favorites = set()  # 收藏的歌曲集合
        self.play_history = []  # 播放历史记录
        self.eq_settings = {"bass": 1.0, "mid": 1.0, "treble": 1.0}  # 均衡器设置
        
        # 加载收藏和播放历史
        self.load_favorites()
        
        pygame.mixer.music.set_volume(self.volume)
        
    def test_play_streaming(self):
        """
        测试流媒体播放功能，用于诊断搜索后不能播放的问题
        按Ctrl+T可手动触发此测试
        """
        print("[TEST] 开始测试流媒体播放功能")
        
        # 直接测试获取流URL
        test_song_info = {"name": "测试歌曲", "artist": "测试艺术家", "platform": "netease"}
        print(f"[TEST] 使用测试歌曲信息: {test_song_info}")
        
        # 调用搜索模块获取流URL
        try:
            stream_url = self.music_search.get_stream_url(test_song_info)
            print(f"[TEST] 获取到流URL: {stream_url}")
            
            # 直接测试播放这个URL
            print("[TEST] 尝试播放测试URL")
            self.stop_playback()
            self.current_song = stream_url
            
            # 简化的播放逻辑，直接使用pygame播放
            try:
                pygame.mixer.music.load(stream_url)
                print("[TEST] 成功加载测试URL")
                pygame.mixer.music.play()
                print("[TEST] 开始播放测试URL")
                self.is_playing = True
                self.is_paused = False
                
                # 更新UI按钮状态
                for child in self.control_frame.winfo_children():
                    if isinstance(child, tk.Button) and child.cget("text") in ["▶", "⏸"]:
                        child.config(text="⏸", bg="#e94560")
                        break
                
                # 更新显示
                self.root.title(f"AP音乐播放器 - 测试播放")
                self.song_title_label.config(text=f"测试播放: 流媒体URL")
                
                print("[TEST] 测试播放成功启动")
                messagebox.showinfo("测试成功", f"流媒体播放测试已启动\nURL: {stream_url[:50]}...")
            except Exception as play_err:
                print(f"[TEST ERROR] 播放测试URL失败: {play_err}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("测试失败", f"播放测试URL失败: {str(play_err)}")
        except Exception as url_err:
            print(f"[TEST ERROR] 获取流URL失败: {url_err}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("测试失败", f"获取流URL失败: {str(url_err)}")
        
        # 创建UI
        self.create_ui()
        
        # 创建动画线程
        self.animation_thread = None
        
        # 启动时提示测试功能
        print("[INFO] 播放器已启动，按Ctrl+T可测试流媒体播放功能")
        # 绑定测试快捷键
        self.root.bind("<Control-t>", lambda event: self.test_play_streaming())
    
    def create_ui(self):
        # 创建菜单栏
        self.create_menu()
        
        # 主内容区域
        content_frame = tk.Frame(self.root, bg="#282828")
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 专辑封面和可视化区域（顶部大区域）
        visual_frame = tk.Frame(content_frame, bg="#1e1e1e", height=300)
        visual_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        visual_frame.pack_propagate(False)
        
        # 动画画布（更改为柱状波形）
        self.canvas = tk.Canvas(visual_frame, bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 歌曲信息显示区域
        info_frame = tk.Frame(content_frame, bg="#282828")
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 歌曲标题
        self.song_title_label = tk.Label(
            info_frame, 
            text="未播放", 
            font=font.Font(family="SimHei", size=14, weight="bold"), 
            bg="#282828", 
            fg="#ffffff",
            anchor="center"
        )
        self.song_title_label.pack(fill=tk.X, pady=(5, 2))
        
        # 字幕显示
        self.subtitle_label = tk.Label(
            info_frame, 
            text="", 
            font=font.Font(family="SimHei", size=12), 
            bg="#282828", 
            fg="#b8b8b8",
            anchor="center",
            wraplength=800
        )
        self.subtitle_label.pack(fill=tk.X, pady=(2, 5))
        
        # 进度条和时间
        progress_frame = tk.Frame(content_frame, bg="#282828", height=40)
        progress_frame.pack(fill=tk.X, padx=10, pady=5)
        progress_frame.pack_propagate(False)
        
        # 使用Frame包裹进度条，居中对齐
        progress_inner_frame = tk.Frame(progress_frame, bg="#282828")
        progress_inner_frame.pack(fill=tk.X, padx=20)
        
        self.time_label = tk.Label(progress_inner_frame, text="00:00", bg="#282828", fg="#cccccc", font=font.Font(size=10))
        self.time_label.pack(side=tk.LEFT)
        
        # 使用自定义样式的进度条
        self.style = ttk.Style()
        self.style.configure("TScale", background="#282828")
        
        self.progress_var = tk.DoubleVar()
        progress_bar = ttk.Scale(
            progress_inner_frame, 
            variable=self.progress_var, 
            from_=0, 
            to=100, 
            orient=tk.HORIZONTAL, 
            command=self.on_seek_start,
            length=600  # 固定长度使布局更稳定
        )
        # 绑定鼠标事件来处理拖动进度条
        progress_bar.bind("<ButtonRelease-1>", self.on_seek_end)
        progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        
        self.duration_label = tk.Label(progress_inner_frame, text="00:00", bg="#282828", fg="#cccccc", font=font.Font(size=10))
        self.duration_label.pack(side=tk.RIGHT)
        
        # 播放控制按钮区域
        controls_frame = tk.Frame(content_frame, bg="#282828", height=60)
        controls_frame.pack(fill=tk.X, padx=10, pady=10)
        controls_frame.pack_propagate(False)
        
        # 创建控制按钮
        self.create_control_buttons(controls_frame)
        
        # 播放列表区域（底部）
        playlist_frame = tk.Frame(content_frame, bg="#282828", height=200)
        playlist_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        playlist_frame.pack_propagate(False)
        
        # 播放列表标题和按钮
        playlist_header = tk.Frame(playlist_frame, bg="#282828", height=30)
        playlist_header.pack(fill=tk.X, padx=5, pady=5)
        playlist_header.pack_propagate(False)
        
        # 播放列表标题
        tk.Label(playlist_header, text="播放列表", font=font.Font(family="SimHei", size=12, weight="bold"), bg="#282828", fg="#ffffff").pack(side=tk.LEFT, padx=5)
        
        # 播放列表控制按钮
        playlist_buttons = tk.Frame(playlist_header, bg="#282828")
        playlist_buttons.pack(side=tk.RIGHT, padx=5)
        
        add_btn = tk.Button(
            playlist_buttons, 
            text="添加歌曲", 
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            command=self.add_songs
        )
        add_btn.pack(side=tk.LEFT, padx=2)
        
        clear_btn = tk.Button(
            playlist_buttons, 
            text="清空列表", 
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            command=self.clear_playlist
        )
        clear_btn.pack(side=tk.LEFT, padx=2)
        
        subtitle_btn = tk.Button(
            playlist_buttons, 
            text="加载字幕", 
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.FLAT,
            padx=10,
            pady=2,
            command=self.load_subtitle
        )
        subtitle_btn.pack(side=tk.LEFT, padx=2)
        
        # 播放列表框
        listbox_frame = tk.Frame(playlist_frame, bg="#1e1e1e")
        listbox_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.playlist_box = tk.Listbox(
            listbox_frame, 
            bg="#1e1e1e", 
            fg="#cccccc", 
            selectbackground="#3e3e3e",
            selectforeground="#ffffff",
            relief=tk.FLAT,
            bd=0
        )
        self.playlist_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 滚动条
        scrollbar = tk.Scrollbar(listbox_frame, orient=tk.VERTICAL, command=self.playlist_box.yview, bg="#3e3e3e", troughcolor="#1e1e1e")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.playlist_box.config(yscrollcommand=scrollbar.set)
        
        # 绑定双击播放
        self.playlist_box.bind("<Double-1>", lambda e: self.toggle_play())
    
    def create_menu(self):
        # 创建菜单栏
        menubar = tk.Menu(self.root, bg="#333333", fg="#ffffff")
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0, bg="#333333", fg="#ffffff")
        file_menu.add_command(label="添加歌曲", command=self.add_songs)
        file_menu.add_command(label="添加网络音乐", command=self.add_streaming_music)
        file_menu.add_command(label="搜索音乐", command=self.search_music)
        file_menu.add_command(label="清空列表", command=self.clear_playlist)
        file_menu.add_command(label="加载字幕", command=self.load_subtitle)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)
        
        # 播放菜单
        play_menu = tk.Menu(menubar, tearoff=0, bg="#333333", fg="#ffffff")
        play_menu.add_command(label="播放/暂停", command=self.toggle_play)
        play_menu.add_command(label="上一首", command=self.prev_song)
        play_menu.add_command(label="下一首", command=self.next_song)
        play_menu.add_command(label="停止", command=self.stop_playback)
        menubar.add_cascade(label="播放", menu=play_menu)
        
        # 添加更多菜单项
        # 播放模式子菜单
        mode_menu = tk.Menu(play_menu, tearoff=0, bg="#333333", fg="#ffffff")
        mode_menu.add_command(label="顺序播放", command=lambda: self.set_play_mode("顺序"))
        mode_menu.add_command(label="随机播放", command=lambda: self.set_play_mode("随机"))
        mode_menu.add_command(label="单曲循环", command=lambda: self.set_play_mode("单曲循环"))
        play_menu.add_cascade(label="播放模式", menu=mode_menu)
        
        # 效果菜单
        effects_menu = tk.Menu(menubar, tearoff=0, bg="#333333", fg="#ffffff")
        effects_menu.add_command(label="均衡器", command=self.show_equalizer)
        effects_menu.add_command(label="显示收藏", command=self.show_favorites)
        menubar.add_cascade(label="效果", menu=effects_menu)
        
        # 将菜单栏添加到窗口
        self.root.config(menu=menubar)
    
    def create_control_buttons(self, parent_frame):
        # 创建一个居中的框架来放置按钮
        center_frame = tk.Frame(parent_frame, bg="#282828")
        center_frame.pack(expand=True)
        
        # 上一首按钮
        self.prev_btn = tk.Button(
            center_frame, 
            text="⏮",  # 使用Unicode字符作为图标
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=4,
            height=2,
            font=font.Font(size=12),
            command=self.prev_song
        )
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        
        # 停止按钮
        self.stop_btn = tk.Button(
            center_frame, 
            text="⏹",  # 使用Unicode字符作为图标
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=4,
            height=2,
            font=font.Font(size=12),
            command=self.stop_playback
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)
        
        # 播放按钮（更大更突出）
        self.play_btn = tk.Button(
            center_frame, 
            text="▶",  # 使用Unicode字符作为图标
            bg="#1db954",  # Spotify绿色，更传统的播放按钮颜色
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=6,
            height=2,
            font=font.Font(size=14),
            command=self.toggle_play
        )
        self.play_btn.pack(side=tk.LEFT, padx=10)
        
        # 下一首按钮
        self.next_btn = tk.Button(
            center_frame, 
            text="⏭",  # 使用Unicode字符作为图标
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=4,
            height=2,
            font=font.Font(size=12),
            command=self.next_song
        )
        self.next_btn.pack(side=tk.LEFT, padx=5)
        
        # 播放模式切换按钮
        self.mode_btn = tk.Button(
            center_frame, 
            text="🔄",  # 默认顺序播放图标
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=3,
            height=2,
            font=font.Font(size=12),
            command=self.toggle_play_mode
        )
        self.mode_btn.pack(side=tk.LEFT, padx=5)
        
        # 收藏按钮
        self.favorite_btn = tk.Button(
            center_frame, 
            text="☆",  # 空心星图标
            bg="#3e3e3e", 
            fg="#ffffff",
            relief=tk.RAISED,
            bd=1,
            width=3,
            height=2,
            font=font.Font(size=12),
            command=self.toggle_favorite
        )
        self.favorite_btn.pack(side=tk.LEFT, padx=5)
        
        # 音量控制（放置在右侧）
        volume_frame = tk.Frame(parent_frame, bg="#282828")
        volume_frame.pack(side=tk.RIGHT, padx=20, pady=10)
        
        volume_label = tk.Label(volume_frame, text="🔊", bg="#282828", fg="#ffffff", font=font.Font(size=12))
        volume_label.pack(side=tk.LEFT, padx=5)
        
        self.volume_var = tk.DoubleVar(value=self.volume * 100)
        volume_bar = ttk.Scale(
            volume_frame, 
            variable=self.volume_var, 
            from_=0, 
            to=100, 
            orient=tk.HORIZONTAL, 
            command=self.set_volume,
            length=100
        )
        volume_bar.pack(side=tk.LEFT)
    
    def add_songs(self):
        songs = filedialog.askopenfilenames(title="选择音乐文件", 
                                          filetypes=[("音频文件", "*.mp3 *.wav *.flac *.ogg *.m4a")])
        
        for song in songs:
            if song not in self.playlist:
                self.playlist.append(song)
                song_name = os.path.basename(song)
                self.playlist_box.insert(tk.END, song_name)
                
    def add_streaming_music(self):
        # 创建输入URL的对话框
        url_window = tk.Toplevel(self.root)
        url_window.title("添加网络音乐")
        url_window.geometry("500x200")
        url_window.configure(bg="#282828")
        url_window.transient(self.root)  # 设置为主窗口的子窗口
        url_window.grab_set()  # 模态窗口
        
        # URL输入标签
        tk.Label(url_window, text="请输入音乐URL:", bg="#282828", fg="#ffffff").pack(pady=10)
        
        # URL输入框
        url_var = tk.StringVar()
        url_entry = tk.Entry(url_window, textvariable=url_var, width=50, font=font.Font(size=12))
        url_entry.pack(pady=5, padx=20)
        url_entry.focus()  # 自动聚焦到输入框
        
        # 示例URL标签
        tk.Label(url_window, text="支持MP3、WAV、FLAC等格式的直链", bg="#282828", fg="#888888", font=font.Font(size=10)).pack(pady=5)
        
        def validate_and_add():
            url = url_var.get().strip()
            if not url:
                messagebox.showwarning("警告", "请输入有效的URL")
                return
            
            # 简单的URL验证
            url_pattern = re.compile(r'^https?://.+$')
            if not url_pattern.match(url):
                messagebox.showwarning("警告", "请输入有效的HTTP/HTTPS URL")
                return
            
            try:
                # 尝试获取URL的基本信息
                # 这里只发送HEAD请求检查URL是否可访问
                req = urllib.request.Request(url, method='HEAD')
                with urllib.request.urlopen(req, timeout=5) as response:
                    content_type = response.headers.get('Content-Type', '')
                    # 验证是否是音频类型
                    if not any(audio_type in content_type.lower() for audio_type in ['audio/', 'mpeg', 'wav', 'flac', 'ogg']):
                        # 如果没有明确的音频类型，至少确保URL以常见音频扩展名结尾
                        if not any(url.lower().endswith(ext) for ext in ['.mp3', '.wav', '.flac', '.ogg', '.m4a']):
                            messagebox.showwarning("警告", "URL可能不是有效的音频文件")
                            # 但仍然允许用户添加，因为有些服务器可能不返回正确的Content-Type
                    
                    # 从URL中提取文件名
                    # 查找最后一个/后面的内容，去掉查询参数
                    song_name = url.split('/')[-1].split('?')[0]
                    if not song_name:
                        song_name = "网络音乐"
                    
                    # 检查URL是否已在播放列表中
                    if url not in self.playlist:
                        self.playlist.append(url)
                        self.playlist_box.insert(tk.END, song_name)
                        messagebox.showinfo("成功", f"已添加网络音乐: {song_name}")
                        url_window.destroy()
                    else:
                        messagebox.showinfo("提示", "该URL已在播放列表中")
            except Exception as e:
                messagebox.showerror("错误", f"添加网络音乐失败: {str(e)}")
        
        # 添加按钮
        btn_frame = tk.Frame(url_window, bg="#282828")
        btn_frame.pack(pady=20)
        
        add_btn = tk.Button(btn_frame, text="添加", command=validate_and_add, bg="#1db954", fg="#ffffff", width=10)
        add_btn.pack(side=tk.LEFT, padx=10)
        
        cancel_btn = tk.Button(btn_frame, text="取消", command=url_window.destroy, bg="#3e3e3e", fg="#ffffff", width=10)
        cancel_btn.pack(side=tk.LEFT, padx=10)
    
    def search_music(self):
        """打开音乐搜索窗口"""
        # 如果搜索窗口已存在，则销毁
        if self.search_window and self.search_window.winfo_exists():
            self.search_window.destroy()
        
        # 创建搜索窗口
        self.search_window = tk.Toplevel(self.root)
        self.search_window.title("音乐搜索")
        self.search_window.geometry("600x500")
        self.search_window.configure(bg="#282828")
        
        # 设置窗口图标和位置
        self.search_window.transient(self.root)
        self.search_window.grab_set()
        
        # 创建主框架
        main_frame = tk.Frame(self.search_window, bg="#282828")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 搜索类型选择
        search_type_frame = tk.Frame(main_frame, bg="#282828")
        search_type_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.search_type_var = tk.StringVar(value="name")
        tk.Radiobutton(search_type_frame, text="按名称", variable=self.search_type_var, value="name", bg="#282828", fg="#ffffff").pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(search_type_frame, text="按ID", variable=self.search_type_var, value="id", bg="#282828", fg="#ffffff").pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(search_type_frame, text="按URL", variable=self.search_type_var, value="url", bg="#282828", fg="#ffffff").pack(side=tk.LEFT, padx=10)
        
        # 平台选择
        platform_frame = tk.LabelFrame(main_frame, text="音乐平台", bg="#282828", fg="#ffffff")
        platform_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.platform_var = tk.StringVar(value="netease")
        platforms = ['netease', 'qq', 'kugou', 'kuwo', 'migu', 'qianqian']
        platform_names = ['网易云', 'QQ音乐', '酷狗音乐', '酷我音乐', '咪咕音乐', '千千音乐']
        
        for i, (platform, name) in enumerate(zip(platforms, platform_names)):
            tk.Radiobutton(platform_frame, text=name, variable=self.platform_var, value=platform, bg="#282828", fg="#ffffff").grid(row=0, column=i, padx=5, pady=5)
        
        # 搜索输入框
        search_input_frame = tk.Frame(main_frame, bg="#282828")
        search_input_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.search_entry = tk.Entry(search_input_frame, font=font.Font(size=12))
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.search_entry.focus()
        
        search_button = tk.Button(search_input_frame, text="搜索", command=self.perform_search, bg="#1db954", fg="#ffffff")
        search_button.pack(side=tk.RIGHT)
        
        # 绑定回车键
        self.search_window.bind('<Return>', lambda event: self.perform_search())
        
        # 搜索结果列表
        results_frame = tk.LabelFrame(main_frame, text="搜索结果", bg="#282828", fg="#ffffff")
        results_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建滚动条
        scrollbar = tk.Scrollbar(results_frame, bg="#3e3e3e")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建结果列表
        self.results_tree = tk.Listbox(results_frame, bg="#1e1e1e", fg="#ffffff", yscrollcommand=scrollbar.set)
        self.results_tree.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.results_tree.yview)
        
        # 操作按钮
        actions_frame = tk.Frame(main_frame, bg="#282828")
        actions_frame.pack(fill=tk.X, pady=(0, 5))
        
        play_button = tk.Button(actions_frame, text="播放", command=self.play_from_search, bg="#1db954", fg="#ffffff")
        play_button.pack(side=tk.LEFT, padx=5)
        
        add_button = tk.Button(actions_frame, text="添加到播放列表", command=self.add_from_search, bg="#3e3e3e", fg="#ffffff")
        add_button.pack(side=tk.LEFT, padx=5)
        
        add_all_button = tk.Button(actions_frame, text="添加全部", command=self.add_all_from_search, bg="#3e3e3e", fg="#ffffff")
        add_all_button.pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_var = tk.StringVar(value="就绪")
        status_label = tk.Label(main_frame, textvariable=self.status_var, bg="#282828", fg="#ffffff", anchor=tk.W)
        status_label.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))
    
    def perform_search(self):
        """执行音乐搜索"""
        keyword = self.search_entry.get().strip()
        if not keyword:
            messagebox.showwarning("警告", "请输入搜索关键词")
            return
        
        search_type = self.search_type_var.get()
        platform = self.platform_var.get()
        
        # 清空之前的结果
        self.results_tree.delete(0, tk.END)
        self.search_results = []
        
        # 更新状态
        self.status_var.set("正在搜索...")
        self.search_window.update()
        
        try:
            # 根据搜索类型执行搜索
            if search_type == "name":
                results = self.music_search.search_by_name(keyword, platform)
            elif search_type == "id":
                results = self.music_search.search_by_id(keyword, platform)
            elif search_type == "url":
                results = self.music_search.search_by_url(keyword)
            else:
                raise ValueError(f"不支持的搜索类型: {search_type}")
            
            # 统一处理结果格式
            songs = []
            if isinstance(results, dict):
                # 检查是否有错误
                if 'error' in results:
                    self.status_var.set(f"搜索失败: {results['error']}")
                    messagebox.showerror("搜索失败", results['error'])
                    return
                
                # 如果是歌曲列表格式
                if 'songs' in results:
                    songs = results['songs']
                # 如果是单个歌曲格式
                elif 'name' in results and 'artist' in results:
                    songs = [results]
            
            # 显示搜索结果
            if songs:
                self.search_results = songs
                for song in songs:
                    # 确保所有必要的字段都存在
                    name = song.get('name', '未知')
                    artist = song.get('artist', '未知')
                    platform_name = song.get('platform_name', song.get('platform', '未知'))
                    display_text = f"{name} - {artist} [{platform_name}]"
                    # Listbox的insert方法不接受text参数，直接插入文本
                    self.results_tree.insert(tk.END, display_text)
                self.status_var.set(f"找到 {len(songs)} 首歌曲")
            else:
                self.status_var.set("未找到匹配的歌曲")
                messagebox.showinfo("提示", "未找到匹配的歌曲")
        except Exception as e:
            error_msg = str(e)
            self.status_var.set(f"搜索出错: {error_msg}")
            messagebox.showerror("错误", f"搜索过程中出错: {error_msg}")
            print(f"搜索错误详情: {e}")  # 添加调试信息
    
    def play_from_search(self):
        """播放搜索结果中的选中歌曲"""
        selected = self.results_tree.curselection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一首歌曲")
            return
        
        index = selected[0]
        if 0 <= index < len(self.search_results):
            song_info = self.search_results[index]
            self.status_var.set(f"正在获取歌曲信息...")
            self.search_window.update()
            
            try:
                # 如果没有完整的歌曲信息，尝试获取
                if 'url' not in song_info:
                    platform = song_info.get('platform', self.platform_var.get())
                    song_id = song_info.get('id')
                    if song_id:
                        song_info = self.music_search.search_by_id(song_id, platform)
                
                if 'error' in song_info:
                    messagebox.showerror("错误", song_info['error'])
                    return
                
                # 获取播放URL
                stream_url = self.music_search.get_stream_url(song_info)
                if not stream_url:
                    messagebox.showerror("错误", "无法获取歌曲播放链接")
                    return
                
                # 构建歌曲信息用于显示
                song_name = f"{song_info.get('name', '未知歌曲')} - {song_info.get('artist', '未知歌手')}"
                
                # 停止当前播放
                self.stop_playback()
                
                # 添加到播放历史
                self.playing_history.append(stream_url)
                
                # 播放歌曲
                self.play_song(song=stream_url, song_info=song_info)
                
                # 关闭搜索窗口
                self.search_window.destroy()
            except Exception as e:
                messagebox.showerror("错误", f"播放失败: {str(e)}")
    
    def add_from_search(self):
        """将选中的歌曲添加到播放列表"""
        selected = self.results_tree.curselection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一首歌曲")
            return
        
        index = selected[0]
        if 0 <= index < len(self.search_results):
            song_info = self.search_results[index]
            self.status_var.set(f"正在获取歌曲信息...")
            self.search_window.update()
            
            try:
                # 如果没有完整的歌曲信息，尝试获取
                if 'url' not in song_info:
                    platform = song_info.get('platform', self.platform_var.get())
                    song_id = song_info.get('id')
                    if song_id:
                        song_info = self.music_search.search_by_id(song_id, platform)
                
                if 'error' in song_info:
                    messagebox.showerror("错误", song_info['error'])
                    return
                
                # 获取播放URL
                stream_url = self.music_search.get_stream_url(song_info)
                if not stream_url:
                    messagebox.showerror("错误", "无法获取歌曲播放链接")
                    return
                
                # 构建歌曲信息用于显示
                song_name = f"{song_info.get('name', '未知歌曲')} - {song_info.get('artist', '未知歌手')}"
                
                # 检查是否已在播放列表中
                if stream_url not in self.playlist:
                    # 添加到播放列表
                    self.playlist.append(stream_url)
                    self.playlist_box.insert(tk.END, song_name)
                    self.status_var.set(f"已添加: {song_name}")
                else:
                    messagebox.showinfo("提示", "该歌曲已在播放列表中")
            except Exception as e:
                messagebox.showerror("错误", f"添加失败: {str(e)}")
    
    def add_all_from_search(self):
        """将所有搜索结果添加到播放列表"""
        if not self.search_results:
            messagebox.showinfo("提示", "没有搜索结果可添加")
            return
        
        added_count = 0
        for i, song_info in enumerate(self.search_results):
            try:
                # 更新状态
                self.status_var.set(f"正在添加第 {i+1}/{len(self.search_results)} 首...")
                self.search_window.update()
                
                # 如果没有完整的歌曲信息，尝试获取
                if 'url' not in song_info:
                    platform = song_info.get('platform', self.platform_var.get())
                    song_id = song_info.get('id')
                    if song_id:
                        song_info = self.music_search.search_by_id(song_id, platform)
                
                if 'error' in song_info:
                    continue
                
                # 获取播放URL
                stream_url = self.music_search.get_stream_url(song_info)
                if not stream_url:
                    continue
                
                # 构建歌曲信息用于显示
                song_name = f"{song_info.get('name', '未知歌曲')} - {song_info.get('artist', '未知歌手')}"
                
                # 检查是否已在播放列表中
                if stream_url not in self.playlist:
                    # 添加到播放列表
                    self.playlist.append(stream_url)
                    self.playlist_box.insert(tk.END, song_name)
                    added_count += 1
            except Exception:
                continue
        
        self.status_var.set(f"成功添加 {added_count} 首歌曲")
        messagebox.showinfo("提示", f"成功添加 {added_count} 首歌曲到播放列表")
    
    def clear_playlist(self):
        self.playlist_box.delete(0, tk.END)
        self.playlist = []
        if self.is_playing:
            self.stop_playback()
    
    def load_subtitle(self):
        subtitle_file = filedialog.askopenfilename(title="选择字幕文件", 
                                                filetypes=[("JSON字幕文件", "*.json"),
                                                          ("文本字幕文件", "*.txt")])
        
        if subtitle_file:
            self.subtitle_file = subtitle_file
            try:
                if subtitle_file.endswith('.json'):
                    with open(subtitle_file, 'r', encoding='utf-8') as f:
                        self.subtitles = json.load(f)
                else:  # 简单的时间戳:文本格式
                    self.subtitles = {}
                    with open(subtitle_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            if ':' in line and ']' in line:
                                try:
                                    # 格式: [mm:ss] 文本内容
                                    time_part, text = line.split(']', 1)
                                    time_part = time_part.strip(' [')
                                    minutes, seconds = map(int, time_part.split(':'))
                                    timestamp = minutes * 60 + seconds
                                    self.subtitles[timestamp] = text.strip()
                                except:
                                    pass
                messagebox.showinfo("成功", f"字幕文件 {os.path.basename(subtitle_file)} 已加载")
            except Exception as e:
                messagebox.showerror("错误", f"加载字幕文件失败: {str(e)}")
    
    def toggle_play(self):
        if not self.playlist:
            messagebox.showwarning("警告", "播放列表为空")
            return
        
        if not self.is_playing:
            # 获取当前选中的歌曲
            selected = self.playlist_box.curselection()
            if not selected:
                # 如果没有选中，播放第一首
                self.playlist_box.selection_set(0)
                selected = (0,)
            
            self.current_song = self.playlist[selected[0]]
            self.play_song()
        else:
            if self.is_paused:
                pygame.mixer.music.unpause()
                self.is_paused = False
                self.play_btn.config(text="⏸", bg="#e94560")
                self.update_animation(True)
            else:
                pygame.mixer.music.pause()
                self.is_paused = True
                self.play_btn.config(text="▶", bg="#4ecca3")
                self.update_animation(False)
    
    def play_song(self, song=None, song_info=None):
        print(f"[DEBUG] 开始播放: song={song}, song_info={song_info}")
        try:
            # 如果提供了新歌曲，更新当前歌曲
            if song:
                self.current_song = song
            
            print(f"[DEBUG] 当前歌曲: {self.current_song}")
            # 检查是否为网络URL
            is_url = self.current_song and self.current_song.startswith(('http://', 'https://'))
            print(f"[DEBUG] 是否为URL: {is_url}")
            
            if is_url:
                # 网络音乐处理逻辑
                self.root.title(f"AP音乐播放器 - 正在缓冲...")
                self.song_title_label.config(text="正在缓冲网络音乐...")
                self.root.update()  # 更新UI以显示缓冲信息
                
                # 创建一个临时文件来存储下载的音乐数据
                # 注意：对于大文件，这不是最优方案，但对演示来说是简单的方法
                # 实际应用中可能需要使用流式播放或分块下载
                try:
                    # 下载音乐文件到内存
                    with urllib.request.urlopen(self.current_song, timeout=10) as response:
                        # 获取文件大小（如果服务器提供）
                        content_length = response.headers.get('Content-Length')
                        if content_length:
                            # 更新标题显示正在下载
                            if song_info and 'name' in song_info and 'artist' in song_info:
                                display_name = f"{song_info['name']} - {song_info['artist']}"
                            else:
                                # 从URL中提取文件名
                                song_name = self.current_song.split('/')[-1].split('?')[0]
                                display_name = song_name
                            
                            self.root.title(f"AP音乐播放器 - 正在下载 ({display_name})")
                            self.song_title_label.config(text=f"正在下载: {display_name}")
                            self.root.update()
                        
                        # 读取数据
                        audio_data = response.read()
                        
                        # 使用BytesIO创建内存文件对象
                        audio_file = io.BytesIO(audio_data)
                        
                        print(f"[DEBUG] 成功下载音频数据，长度: {len(audio_data)} 字节")
                        # 加载并播放音乐
                        try:
                            pygame.mixer.music.load(audio_file)
                            print("[DEBUG] 成功加载音频文件")
                            pygame.mixer.music.play()
                            print("[DEBUG] 开始播放音乐")
                        except pygame.error as pygame_err:
                            print(f"[ERROR] pygame播放错误: {pygame_err}")
                            # 如果pygame播放失败，尝试直接使用URL
                            try:
                                print("[DEBUG] 尝试直接使用URL播放")
                                pygame.mixer.music.load(self.current_song)
                                pygame.mixer.music.play()
                                print("[DEBUG] 成功使用URL直接播放")
                            except Exception as url_err:
                                print(f"[ERROR] URL直接播放失败: {url_err}")
                                raise Exception(f"无法播放音频: pygame错误: {pygame_err}, URL播放错误: {url_err}")
                        
                        # 清除缓冲信息，更新歌曲信息
                        self.is_playing = True
                        self.is_paused = False
                        self.play_btn.config(text="⏸", bg="#e94560")
                        
                        # 更新歌曲信息显示
                        if song_info and 'name' in song_info and 'artist' in song_info:
                            display_name = f"{song_info['name']} - {song_info['artist']}"
                        else:
                            # 从URL中提取文件名
                            song_name = self.current_song.split('/')[-1].split('?')[0]
                            display_name = os.path.splitext(song_name)[0]
                        
                        self.root.title(f"AP音乐播放器 - {display_name}")
                        self.song_title_label.config(text=display_name)
                        
                        # 对于网络音乐，我们无法准确获取时长，设为0
                        self.current_song_duration = 0
                        
                        # 更新收藏按钮状态（网络音乐默认不收藏）
                        self.favorite_btn.config(text="☆", fg="#ffffff")
                except Exception as e:
                    print(f"[ERROR] 加载网络音乐失败: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    messagebox.showerror("错误", f"加载网络音乐失败: {str(e)}")
                    self.is_playing = False
                    return
            else:
                # 本地音乐处理逻辑（原有代码）
                print(f"[DEBUG] 处理本地音乐: {self.current_song}")
                try:
                    pygame.mixer.music.load(self.current_song)
                    print("[DEBUG] 成功加载本地音频文件")
                    pygame.mixer.music.play()
                    print("[DEBUG] 开始播放本地音乐")
                    self.is_playing = True
                    self.is_paused = False
                    self.play_btn.config(text="⏸", bg="#e94560")
                except Exception as local_err:
                    print(f"[ERROR] 本地音乐播放失败: {local_err}")
                    import traceback
                    traceback.print_exc()
                    messagebox.showerror("错误", f"播放本地音乐失败: {str(local_err)}")
                    self.is_playing = False
                    return
                
                # 获取歌曲时长和名称
                song_name = os.path.basename(self.current_song)
                # 移除文件扩展名
                song_name_no_ext = os.path.splitext(song_name)[0]
                self.root.title(f"AP音乐播放器 - {song_name_no_ext}")
                # 更新歌曲标题显示
                self.song_title_label.config(text=song_name_no_ext)
                
                # 更新收藏按钮状态
                if self.current_song in self.favorites:
                    self.favorite_btn.config(text="★", fg="#ffd700")  # 实心星，金色
                else:
                    self.favorite_btn.config(text="☆", fg="#ffffff")  # 空心星，白色
                
                # 记录播放历史
                if self.current_song not in self.play_history:
                    self.play_history.append(self.current_song)
                    if len(self.play_history) > 50:  # 限制历史记录数量
                        self.play_history.pop(0)
                
                # 预加载并缓存歌曲时长，避免每次更新进度时重新加载
                try:
                    # 保存当前播放位置
                    current_pos = pygame.mixer.music.get_pos()
                    # 获取时长并缓存
                    sound_obj = pygame.mixer.Sound(self.current_song)
                    self.current_song_duration = sound_obj.get_length()
                    # 恢复播放位置
                    if current_pos > 0:
                        pygame.mixer.music.set_pos(current_pos / 1000)
                except Exception:
                    # 如果获取时长失败，设置为0
                    self.current_song_duration = 0
            
            # 开始更新进度条
            self.update_progress()
            
            # 启动动画
            self.update_animation(True)
            
        except Exception as e:
            print(f"[ERROR] 播放失败: {str(e)}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("错误", f"播放失败: {str(e)}")
            self.is_playing = False
    
    def stop_playback(self):
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.current_time = 0
        self.progress_var.set(0)
        self.time_label.config(text="00:00")
        self.play_btn.config(text="▶", bg="#4ecca3")
        
        # 重置歌曲标题
        self.song_title_label.config(text="未播放")
        
        # 停止动画
        self.update_animation(False)
    
    def prev_song(self):
        if not self.playlist:
            return
        
        current_index = self.playlist_box.curselection()
        if not current_index:
            return
        
        new_index = (current_index[0] - 1) % len(self.playlist)
        self.playlist_box.selection_clear(0, tk.END)
        self.playlist_box.selection_set(new_index)
        self.playlist_box.see(new_index)
        
        self.stop_playback()
        self.current_song = self.playlist[new_index]
        self.play_song()
    
    def next_song(self):
        if not self.playlist:
            return
        
        # 停止当前播放
        self.stop_playback()
        
        # 根据播放模式决定下一首歌
        if self.play_mode == "随机":
            # 随机播放模式，随机选择一首不同的歌曲
            if len(self.playlist) > 1:
                current_index = self.playlist.index(self.current_song) if self.current_song else -1
                next_index = current_index
                while next_index == current_index:
                    next_index = random.randint(0, len(self.playlist) - 1)
            else:
                next_index = 0
        else:
            # 顺序播放模式，选择下一首歌曲
            current_index = self.playlist.index(self.current_song) if self.current_song else -1
            next_index = (current_index + 1) % len(self.playlist)
        
        # 设置下一首歌曲并播放
        self.current_song = self.playlist[next_index]
        self.playlist_box.selection_clear(0, tk.END)
        self.playlist_box.selection_set(next_index)
        self.playlist_box.see(next_index)  # 滚动到选中项
        self.play_song()
    
    def update_progress(self):
        if self.is_playing and not self.is_paused and not self.is_seeking:
            try:
                self.current_time = pygame.mixer.music.get_pos() / 1000  # 转换为秒
                
                # 使用缓存的时长，避免每次都重新加载
                duration = self.current_song_duration
                
                # 检查是否为网络音乐
                is_url = self.current_song and self.current_song.startswith(('http://', 'https://'))
                
                # 如果是本地音乐且缓存的时长为0，尝试再次获取
                if not is_url and duration == 0:
                    try:
                        sound_obj = pygame.mixer.Sound(self.current_song)
                        duration = sound_obj.get_length()
                        self.current_song_duration = duration
                    except Exception:
                        pass
                
                # 更新进度条
                if duration > 0:
                    progress = (self.current_time / duration) * 100
                    self.progress_var.set(progress)
                    self.duration_label.config(text=self.format_time(duration))
                    
                    # 检查是否播放完毕
                    if self.current_time >= duration:
                        if self.play_mode == "单曲循环":
                            # 单曲循环模式下重新播放当前歌曲
                            self.play_song()
                        else:
                            self.next_song()
                        return
                else:
                    # 对于时长未知的情况（如网络音乐），进度条设置为简单的递增显示
                    # 不修改总时长标签
                    if is_url:
                        # 对于网络音乐，显示为"--:--"
                        self.duration_label.config(text="--:--")
                    else:
                        self.duration_label.config(text="00:00")
                
                # 更新时间标签
                self.time_label.config(text=self.format_time(self.current_time))
                
                # 更新字幕
                self.update_subtitle(self.current_time)
                
                # 检查是否需要自动下一曲（对于网络音乐，当播放停止时会触发）
                if not pygame.mixer.music.get_busy() and self.is_playing:
                    # 播放已结束但我们的标志仍为正在播放，说明网络音乐播放完毕
                    if self.play_mode != "单曲循环":
                        self.next_song()
                    else:
                        self.play_song()
                    return
                
                # 继续更新
                self.root.after(1000, self.update_progress)
            except Exception as e:
                # 如果获取时长失败，使用简单的更新
                self.time_label.config(text=self.format_time(self.current_time))
                self.root.after(1000, self.update_progress)
    
    def format_time(self, seconds):
        minutes, seconds = divmod(int(seconds), 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def on_seek_start(self, value):
        # 用户开始拖动进度条时设置标记
        self.is_seeking = True
        
    def on_seek_end(self, event=None):
        # 用户释放进度条时执行跳转
        if not self.is_playing or not self.current_song:
            self.is_seeking = False
            return
        
        try:
            # 获取当前进度条的值
            value = self.progress_var.get()
            
            # 使用缓存的时长
            duration = self.current_song_duration
            
            # 如果缓存的时长为0，尝试获取
            if duration == 0:
                try:
                    sound_obj = pygame.mixer.Sound(self.current_song)
                    duration = sound_obj.get_length()
                    self.current_song_duration = duration
                except Exception:
                    self.is_seeking = False
                    return
            
            # 计算新的播放位置并跳转
            new_time = (float(value) / 100) * duration
            pygame.mixer.music.set_pos(new_time)
            self.current_time = new_time
            
            # 更新时间标签
            self.time_label.config(text=self.format_time(new_time))
            
            # 重新开始更新进度条
            self.update_progress()
            
        except Exception as e:
            print(f"跳转失败: {str(e)}")
        finally:
            # 无论成功失败都要重置标记
            self.is_seeking = False
    
    # 保留旧的seek方法以兼容
    def seek(self, value):
        pass
    
    def set_volume(self, value):
        self.volume = float(value) / 100
        # 应用均衡器效果（简单实现）
        adjusted_volume = self.volume
        # 这里简化处理，实际可以使用更复杂的音频处理库来实现真正的均衡器
        pygame.mixer.music.set_volume(adjusted_volume)
    
    def toggle_play_mode(self):
        # 循环切换播放模式
        modes = ["顺序", "随机", "单曲循环"]
        current_index = modes.index(self.play_mode)
        new_index = (current_index + 1) % len(modes)
        self.set_play_mode(modes[new_index])
    
    def set_play_mode(self, mode):
        self.play_mode = mode
        # 更新模式按钮图标
        if mode == "顺序":
            self.mode_btn.config(text="🔄")
        elif mode == "随机":
            self.mode_btn.config(text="🔀")
        elif mode == "单曲循环":
            self.mode_btn.config(text="🔂")
    
    def toggle_favorite(self):
        if not self.current_song:
            return
        
        # 检查是否为网络音乐
        is_url = self.current_song.startswith(('http://', 'https://'))
        
        if is_url:
            # 网络音乐不支持收藏
            messagebox.showinfo("提示", "网络音乐暂不支持收藏功能")
            return
        
        if self.current_song in self.favorites:
            self.favorites.remove(self.current_song)
            self.favorite_btn.config(text="☆", fg="#ffffff")
            messagebox.showinfo("成功", "已从收藏中移除")
        else:
            self.favorites.add(self.current_song)
            self.favorite_btn.config(text="★", fg="#ffd700")
            messagebox.showinfo("成功", "已添加到收藏")
        
        # 保存收藏列表
        self.save_favorites()
    
    def load_favorites(self):
        # 从文件加载收藏列表
        try:
            if os.path.exists("favorites.json"):
                with open("favorites.json", "r", encoding="utf-8") as f:
                    self.favorites = set(json.load(f))
        except Exception as e:
            print(f"加载收藏列表失败: {str(e)}")
            self.favorites = set()
    
    def save_favorites(self):
        # 保存收藏列表到文件
        try:
            with open("favorites.json", "w", encoding="utf-8") as f:
                json.dump(list(self.favorites), f, ensure_ascii=False)
        except Exception as e:
            print(f"保存收藏列表失败: {str(e)}")
    
    def show_equalizer(self):
        # 创建均衡器窗口
        eq_window = tk.Toplevel(self.root)
        eq_window.title("均衡器")
        eq_window.geometry("400x300")
        eq_window.configure(bg="#282828")
        eq_window.transient(self.root)  # 设置为主窗口的子窗口
        eq_window.grab_set()  # 模态窗口
        
        # 创建均衡器滑块
        tk.Label(eq_window, text="低音", bg="#282828", fg="#ffffff").pack(pady=5)
        bass_scale = tk.Scale(eq_window, from_=0.1, to=2.0, resolution=0.1, orient=tk.HORIZONTAL,
                             bg="#282828", fg="#ffffff", troughcolor="#3e3e3e",
                             variable=tk.DoubleVar(value=self.eq_settings["bass"]),
                             command=lambda val: self.update_eq("bass", float(val)))
        bass_scale.pack(fill=tk.X, padx=20)
        
        tk.Label(eq_window, text="中音", bg="#282828", fg="#ffffff").pack(pady=5)
        mid_scale = tk.Scale(eq_window, from_=0.1, to=2.0, resolution=0.1, orient=tk.HORIZONTAL,
                            bg="#282828", fg="#ffffff", troughcolor="#3e3e3e",
                            variable=tk.DoubleVar(value=self.eq_settings["mid"]),
                            command=lambda val: self.update_eq("mid", float(val)))
        mid_scale.pack(fill=tk.X, padx=20)
        
        tk.Label(eq_window, text="高音", bg="#282828", fg="#ffffff").pack(pady=5)
        treble_scale = tk.Scale(eq_window, from_=0.1, to=2.0, resolution=0.1, orient=tk.HORIZONTAL,
                               bg="#282828", fg="#ffffff", troughcolor="#3e3e3e",
                               variable=tk.DoubleVar(value=self.eq_settings["treble"]),
                               command=lambda val: self.update_eq("treble", float(val)))
        treble_scale.pack(fill=tk.X, padx=20)
        
        # 重置按钮
        reset_btn = tk.Button(eq_window, text="重置", command=self.reset_equalizer,
                            bg="#3e3e3e", fg="#ffffff")
        reset_btn.pack(pady=20)
    
    def update_eq(self, band, value):
        # 更新均衡器设置
        self.eq_settings[band] = value
        # 这里只是保存设置，实际的均衡器效果需要更复杂的音频处理
        # 如果正在播放，可以在这里应用新的均衡器设置
    
    def reset_equalizer(self):
        # 重置均衡器设置
        self.eq_settings = {"bass": 1.0, "mid": 1.0, "treble": 1.0}
    
    def show_favorites(self):
        # 显示收藏列表窗口
        if not self.favorites:
            messagebox.showinfo("提示", "您还没有收藏任何歌曲")
            return
        
        fav_window = tk.Toplevel(self.root)
        fav_window.title("我的收藏")
        fav_window.geometry("500x400")
        fav_window.configure(bg="#282828")
        fav_window.transient(self.root)  # 设置为主窗口的子窗口
        
        # 创建收藏列表
        fav_listbox = tk.Listbox(fav_window, bg="#1e1e1e", fg="#cccccc",
                               selectbackground="#3e3e3e", selectforeground="#ffffff",
                               relief=tk.FLAT, bd=0)
        fav_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 添加收藏的歌曲到列表
        for song_path in self.favorites:
            song_name = os.path.basename(song_path)
            fav_listbox.insert(tk.END, song_name)
        
        # 播放按钮
        def play_from_favorites():
            selection = fav_listbox.curselection()
            if not selection:
                return
            
            # 获取选中的歌曲路径
            selected_song_name = fav_listbox.get(selection[0])
            selected_song_path = None
            
            # 查找完整路径
            for path in self.favorites:
                if os.path.basename(path) == selected_song_name:
                    selected_song_path = path
                    break
            
            if selected_song_path:
                # 如果歌曲不在当前播放列表中，添加它
                if selected_song_path not in self.playlist:
                    self.playlist.append(selected_song_path)
                    song_name = os.path.basename(selected_song_path)
                    self.playlist_box.insert(tk.END, song_name)
                
                # 选择并播放这首歌
                index = self.playlist.index(selected_song_path)
                self.playlist_box.selection_clear(0, tk.END)
                self.playlist_box.selection_set(index)
                self.playlist_box.see(index)
                
                self.stop_playback()
                self.current_song = selected_song_path
                self.play_song()
                fav_window.destroy()
        
        play_btn = tk.Button(fav_window, text="播放选中歌曲", command=play_from_favorites,
                           bg="#1db954", fg="#ffffff")
        play_btn.pack(pady=10)
    
    def update_subtitle(self, current_time):
        # 查找当前时间对应的字幕
        closest_time = None
        for timestamp in sorted(self.subtitles.keys()):
            if timestamp <= current_time:
                closest_time = timestamp
            else:
                break
        
        if closest_time is not None:
            self.subtitle_label.config(text=self.subtitles[closest_time])
        else:
            self.subtitle_label.config(text="")
    
    def update_animation(self, running):
        if running and not self.animation_running:
            self.animation_running = True
            self.animation_thread = threading.Thread(target=self.animate, daemon=True)
            self.animation_thread.start()
        else:
            self.animation_running = False
    
    def animate(self):
        # 创建传统播放器风格的柱状波形动画
        width = self.canvas.winfo_width() or 740
        height = self.canvas.winfo_height() or 200
        
        # 柱状图参数
        num_bars = 30  # 柱状图数量
        bar_width = max(3, (width - (num_bars + 1) * 4) // num_bars)  # 柱状图宽度
        bar_data = [0] * num_bars  # 存储每个柱状图的高度
        
        # 颜色渐变配置
        colors = [
            (29, 185, 84),    # Spotify绿色
            (30, 215, 96),
            (76, 217, 100),
            (114, 230, 120),
            (133, 235, 136)
        ]
        
        while self.animation_running:
            try:
                # 更新画布尺寸
                width = self.canvas.winfo_width() or 740
                height = self.canvas.winfo_height() or 200
                bar_width = max(3, (width - (num_bars + 1) * 4) // num_bars)
                
                # 清空画布
                self.canvas.delete("all")
                
                # 更新柱状图数据
                if self.is_playing and not self.is_paused:
                    # 活跃播放时的动态效果
                    for i in range(num_bars):
                        # 随机波动模拟音频响应
                        if random.random() > 0.7:
                            bar_data[i] = random.randint(height // 8, height * 3 // 4)
                        else:
                            # 逐渐回落
                            bar_data[i] = max(2, bar_data[i] - random.randint(1, 5))
                else:
                    # 暂停或停止时的效果
                    for i in range(num_bars):
                        bar_data[i] = max(2, bar_data[i] - 1)
                
                # 计算柱状图位置
                start_x = (width - (num_bars * bar_width + (num_bars - 1) * 4)) // 2
                center_y = height // 2
                
                # 绘制柱状图
                for i in range(num_bars):
                    # 选择颜色（渐变效果）
                    color_idx = min(i % len(colors), len(colors) - 1)
                    color = colors[color_idx]
                    
                    # 计算位置
                    x = start_x + i * (bar_width + 4)
                    bar_height = bar_data[i]
                    
                    # 绘制上半部分柱状图
                    self.canvas.create_rectangle(
                        x, center_y - bar_height,
                        x + bar_width, center_y,
                        fill=f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}",
                        outline=""
                    )
                    
                    # 绘制下半部分柱状图（对称）
                    self.canvas.create_rectangle(
                        x, center_y,
                        x + bar_width, center_y + bar_height,
                        fill=f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}",
                        outline=""
                    )
                
                # 绘制中心线
                self.canvas.create_line(
                    0, center_y,
                    width, center_y,
                    fill="#333333",
                    width=1
                )
                
                # 小延迟控制帧率
                time.sleep(0.03)
            except Exception as e:
                pass
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    root = tk.Tk()
    app = MusicPlayer(root)
    app.run()