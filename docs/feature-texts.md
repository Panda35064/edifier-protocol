# Edifier Connect v8.5.8 全量功能 UI 文本对照表（官方中/英）

> **数据来源**: 从 `Edifier Connect v8.5.8` 的 `resources.arsc` 直接解析全部 **`4049`** 条 `R.string` 字符串资源，并与 `classes4.dex` 中的 `com.edifier.lib_base.handler.CommandParserHelper`（132 个文案映射方法）及 `com.edifier.lib_base.protocol.*` 精确绑定。
> **配套 JSON 文件**（位于 `schema/`，可直接生成 Android `strings.xml`）：
> - `strings_zh_en.json` — 全量 4049 条 `R.string` 中/英字典
> - `schema/feature_texts.json` — 按功能域分类整理的干净中英文案 JSON
> - `feature_texts_full.json` — 包含 `CommandParserHelper` 全量 132 方法原始映射

---

## 1. `0xD8` 核心能力位 → 官方 UI 文本速查

| `0xD8` 位置 | 字段名 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|---|
| `p[0] bit 0..3` | `ncGroupIndex / isSupportNc` | `setting_cs_noise_cancellation_mode` | 降噪模式 | Noise Control |
| `p[2] bit 0` | `isSupportGetBluetoothName` | `device_name_` | 设备名称 | Device name |
| `p[4] bit 0` | `isSupportGetBluetoothMac` | `mac_adrress` | MAC地址 | MAC address |
| `p[5] bit 0` | `isSupportGetDeviceVersion` | `device_version` | 固件版本 | Firmware version |
| `p[6] bit 0` | `isSupportDisconnectA2dp` | `menu_dis_ble` | 断开蓝牙 | Disconnect Bluetooth |
| `p[7] bit 0` | `isSupportRepair` | `dig_repair_title` | 重新配对 | Re-pair |
| `p[8] bit 0` | `isSupportAutoShutdownWithoutAudioInput` | `frame_no_audio_off` | 无音源输入自动关机 | Auto-off with no audio source |
| `p[9]` | `timerShutdownGroupIndex / isSupportTimerShutdown` | `frame_timer_off` | 定时关机 | Shutdown timer |
| `p[10] bit 0` | `isSupportShutdown` | `frame_headphone_off` | 耳机关机 | Power off |
| `p[11] bit 0` | `isSupportShowManual` | `menu_manual` | 用户手册 | User manual |
| `p[13]` | `eqGroupIndex` | `sound_settings` | 音效设置 | Sound Effects |
| `p[15] bit 7` | `isSupportShake` | `menu_shake` | 震动设置 | Vibration setting |
| `p[16]` | `tap` | `control_settings` | 操控设置 | Control settings |
| `p[17] bit 1` | `isSupportBeepSwitchSettings` | `menu_sound` | 提示音 | Prompt tone |
| `p[17] bit 2` | `isSupportInEarDetectionSettings` | `menu_inear` | 佩戴检测 | Wearing  /  detection |
| `p[17] bit 3` | `isSupportTapSensitiveSettings` | `tap_sensitivity` | 敲击灵敏度 | Tap sensitivity |
| `p[17] bit 4` | `isSupportBeepVolumeSettings` | `voice_level_setting` | 耳机提示音量 | Prompt volume |
| `p[17] bit 5` | `isSupportDeviceResetSettings` | `restore_factory` | 恢复出厂设置 | Factory settings |
| `p[17] bit 6` | `isSupportScene` | `setting_cs_sound_mode` | 场景模式 | Sound Modes |
| `p[18] bit 0` | `isSupportWearingFitDetection` | `compactness` | 耳机佩戴贴合度检测 | Fit detection |
| `p[18] bit 1` | `isSupportLHDC` | `lhdc` | LHDC | LHDC |
| `p[18] bit 2` | `isSupportLDAC` | `ldac` | LDAC | LDAC |
| `p[18] bit 4` | `isSupportAntiWindNoiseSettings` | `setting_cs_wind_reduction` | 防风噪 | Wind reduction |
| `p[18] bit 6` | `isSupportClearPairingRecord` | `clear_pair_record` | 清除配对记录 | Clear pairing record |
| `p[19] bit 7` | `isSupportAmbientLight` | `ambient_light_switch` | 氛围灯开关 | Lighting |
| `p[20] bit 0` | `isSupportSoundSpace` | `setting_cs_spatial_audio_2` | 空间音效 | Spatial sound |
| `p[20] bit 4` | `isSupportHearingProtection` | `hearing_protection` | 听力呵护 | Safe volume |
| `p[20] bit 7` | `isSupportMultiConnection` | `double_device_connect` | 双设备连接 | Dual-device connection |
| `p[21] bit 0` | `isSupportTimeCalibration` | `time_calibration` | 时间校准 | Clock synchronization |
| `p[22] bit 0` | `isSupportHdAudioCodec` | `hd_audio_codec` | 高清音频编解码 | HD audio codec |
| `p[22] bit 5` | `isSupportHealthyTip` | `healthy_tip` | 健康使用提醒 | Break timer |
| `p[22] bit 6` | `isSupportBluetoothPairRecord` | `bt_connect_log_title` | 蓝牙配对记录 | Bluetooth devices |
| `p[23] bit 1` | `isSupportMic` | `mic_setting` | 麦克风设置 | 麦克风设置 |
| `p[25] bit 6` | `isSupportSmartNoTakeOff` | `smart_no_take_off` | 智能免摘 | Touch-to-Chat |
| `p[29] bit 5` | `isSupportDolbyAudio` | `setting_cs_dubi` | 杜比音效 | Dolby Audio |
| `p[30] bit 2` | `isSupportGestureLearning` | `gesture_learning` | 手势学习 | Gesture Tutorial |

---

## 2. 设置页面分类与设置项文案

### 2.1 `SettingCategory`（4 大分组）

| `SettingCategory` 子类 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `SettingCategory$About` | `setting_about_earphone` | 关于耳机 | About Device |
| `SettingCategory$About` | `setting_about_speaker` | 关于音箱 | About Device |
| `SettingCategory$Application` | `setting_category_application` | 应用 | Features |
| `SettingCategory$Connection` | `setting_connect` | 连接设置 | Connection Settings |
| `SettingCategory$Shutdown` | `setting_powerOff` | 关机设置 | Power Off Settings |

### 2.2 `SettingItem`（22 项标准设置项）

| `SettingItem` 子类 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `SettingItem$AutoShutdownNoInput` | `frame_no_audio_off` | 无音源输入自动关机 | Auto-off with no audio source |
| `SettingItem$BluetoothAddress` | `mac_adrress` | MAC地址 | MAC address |
| `SettingItem$BluetoothDisconnect` | `menu_dis_ble` | 断开蓝牙 | Disconnect Bluetooth |
| `SettingItem$BluetoothDoubleConnect` | `double_device_connect` | 双设备连接 | Dual-device connection |
| `SettingItem$BluetoothPairClear` | `clear_pair_record` | 清除配对记录 | Clear pairing record |
| `SettingItem$BluetoothPairRecord` | `bt_connect_log_title` | 蓝牙配对记录 | Bluetooth devices |
| `SettingItem$BluetoothRepair` | `dig_repair_title` | 重新配对 | Re-pair |
| `SettingItem$DeviceName` | `device_name_` | 设备名称 | Device name |
| `SettingItem$Drainage` | `drainage_option` | 排水功能 | Drainage feature |
| `SettingItem$EarPhoneLight` | `tws_light` | 耳机提示灯光 | Turn off the indicator |
| `SettingItem$EarPhoneShutdown` | `frame_headphone_off` | 耳机关机 | Power off |
| `SettingItem$FindHeadphones` | `find_headphones` | 找回耳机 | Find My Product |
| `SettingItem$FirmwareVersion` | `device_version` | 固件版本 | Firmware version |
| `SettingItem$FitDetection` | `compactness` | 耳机佩戴贴合度检测 | Fit detection |
| `SettingItem$HealthyTip` | `healthy_tip` | 健康使用提醒 | Break timer |
| `SettingItem$HearingProtection` | `hearing_protection` | 听力呵护 | Safe volume |
| `SettingItem$NoInputLight` | `no_input_light_setting` | 无音源输入耳机闪灯提醒 | Flash without audio input |
| `SettingItem$RestoreFactory` | `restore_factory` | 恢复出厂设置 | Factory settings |
| `SettingItem$TimerShutdown` | `frame_timer_off` | 定时关机 | Shutdown timer |
| `SettingItem$UserManual` | `menu_manual` | 用户手册 | User manual |
| `SettingItem$VerifyAuthenticity` | `check_the_authenticity` | 查验真伪 | Verify product |
| `SettingItem$WearingGuide` | `wearing_guidelines` | 佩戴指引 | Wearing instructions |

### 2.3 `CommandParserHelper.getEarphoneSettings`（耳机设置页全量 39 项文案）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `menu_manual` | 用户手册 | User manual |
| `mic_setting` | 麦克风设置 | 麦克风设置 |
| `gesture_learning` | 手势学习 | Gesture Tutorial |
| `wearing_guidelines` | 佩戴指引 | Wearing instructions |
| `bt_connect_log_title` | 蓝牙配对记录 | Bluetooth devices |
| `healthy_tip` | 健康使用提醒 | Break timer |
| `drainage_option` | 排水功能 | Drainage feature |
| `heart_rate_check` | 心率检测 | Heart rate detection |
| `blood_oxygen_check` | 血氧检测 | Blood oxygen detection |
| `wind_noise_cancel` | 抗风噪 | Wind reduction |
| `setting_cs_noise_cancellation_mode` | 降噪模式 | Noise Control |
| `voice_control` | 语音控制 | Voice control |
| `smart_no_take_off` | 智能免摘 | Touch-to-Chat |
| `app_setting_loudness_control` | 等响度调节 | 等响度调节 |
| `control_settings` | 操控设置 | Control settings |
| `hd_audio_codec` | 高清音频编解码 | HD audio codec |
| `ldac` | LDAC | LDAC |
| `lhdc` | LHDC | LHDC |
| `menu_inear_` | 佩戴检测 | Wearing detection |
| `compactness` | 耳机佩戴贴合度检测 | Fit detection |
| `double_device_connect` | 双设备连接 | Dual-device connection |
| `find_headphones` | 找回耳机 | Find My Product |
| `find_earbuds` | 找回耳机 | Find my earbuds |
| `voice_level_setting` | 耳机提示音量 | Prompt volume |
| `tws_prompt` | 耳机提示音开关 | Prompt tone |
| `menu_sound` | 提示音 | Prompt tone |
| `tws_light` | 耳机提示灯光 | Turn off the indicator |
| `ambient_lighting_settings` | 氛围灯设置 | Light effects |
| `light_setting` | 灯光设置 | Flashlight |
| `hearing_protection` | 听力呵护 | Safe volume |
| `frame_no_audio_off` | 无音源输入自动关机 | Auto-off with no audio source |
| `frame_timer_off` | 定时关机 | Shutdown timer |
| `dig_dis_a2dp_title_n` | 断开蓝牙 | Disconnect  /  Bluetooth |
| `dig_repair_title` | 重新配对 | Re-pair |
| `clear_pair_record` | 清除配对记录 | Clear pairing record |
| `restore_factory` | 恢复出厂设置 | Factory settings |
| `check_the_authenticity` | 查验真伪 | Verify product |
| `setting_cs_game_mode` | 游戏模式 | Game mode |
| `menu_shake` | 震动设置 | Vibration setting |

### 2.4 `CommandParserHelper.getSpeakerSettingsByNewSkin`（音箱设置页 33 项文案）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `device_name_` | 设备名称 | Device name |
| `menu_dis_ble` | 断开蓝牙 | Disconnect Bluetooth |
| `dig_repair_title` | 重新配对 | Re-pair |
| `double_device_connect` | 双设备连接 | Dual-device connection |
| `bt_connect_log_title` | 蓝牙配对记录 | Bluetooth devices |
| `clear_pair_record` | 清除配对记录 | Clear pairing record |
| `hd_audio_codec` | 高清音频编解码 | HD audio codec |
| `subout_output_level` | SUB OUT输出电平 | SUB OUT输出电平 |
| `frame_timer_off` | 定时关机 | Shutdown timer |
| `saving_mode` | 省电模式 | Power saving mode |
| `frame_no_audio_off` | 无音源输入自动关机 | Auto-off with no audio source |
| `tf_card_setting` | TF卡设置 | microSD (TF) Card Settings |
| `tws_light` | 耳机提示灯光 | Turn off the indicator |
| `no_input_light_setting` | 无音源输入耳机闪灯提醒 | Flash without audio input |
| `drainage_option` | 排水功能 | Drainage feature |
| `find_headphones` | 找回耳机 | Find My Product |
| `find_earbuds` | 找回耳机 | Find my earbuds |
| `compactness` | 耳机佩戴贴合度检测 | Fit detection |
| `hearing_protection` | 听力呵护 | Safe volume |
| `healthy_tip` | 健康使用提醒 | Break timer |
| `menu_manual` | 用户手册 | User manual |
| `wearing_guidelines` | 佩戴指引 | Wearing instructions |
| `device_version` | 固件版本 | Firmware version |
| `device_mac` | 蓝牙地址 | Mac |
| `check_the_authenticity` | 查验真伪 | Verify product |
| `restore_factory` | 恢复出厂设置 | Factory settings |
| `setting_connect` | 连接设置 | Connection Settings |
| `vol_settings_tips` | 声音设置 | Sound Settings |
| `setting_powerOff` | 关机设置 | Power Off Settings |
| `system_settings` | 系统设置 | System Settings |
| `setting_application` | 应用 | Features |
| `setting_about_speaker` | 关于音箱 | About Device |
| `setting_about_earphone` | 关于耳机 | About Device |

---

## 3. 降噪 / 通透 / 防风噪模式文案（ANC，共 42 条）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `setting_cs_medium_noise_cancellation_n` | 舒适降噪 | Medium noise  / cancellation |
| `setting_cs_medium_noise_cancellation` | 舒适降噪 | Medium noise cancellation |
| `setting_cs_ambient_sound_n` | 环境声 | Ambient  / sound |
| `setting_cs_noise_cancellation_off` | 降噪关 | Noise cancellation off |
| `setting_cs_adaptive_short` | 自适应降噪 | Adaptive |
| `setting_cs_adaptive_noise_cancellation` | 自适应降噪 | Adaptive noise cancellation |
| `setting_cs_high_noise_cancellation` | 深度降噪 | High noise cancellation |
| `setting_cs_noise_cancellation_mode` | 降噪模式 | Noise Control |
| `noise_mode_switch` | 降噪模式切换 | Noise Control |
| `ambient_gain_0` | 突出人声 | Vocal Enhancement |
| `ambient_balance` | 平衡 | Classic |
| `ambient_background_boost` | 突出背景声 | Background Boost |
| `ambient_adaptive_transparency` | 透音自适应 | Adaptive Transparency |
| `setting_cs_wind_reduction` | 防风噪 | Wind reduction |
| `setting_cs_ambient_sound` | 环境声 | Ambient sound |
| `setting_cs_noise_cancellation_scene` | 场景降噪 | Scenarios |
| `setting_cs_broad_high` | 深度 | High |
| `anc_cabin` | 机舱 | Airplane |
| `anc_high_speed_rail` | 高铁 | Train |
| `anc_inside` | 室内 | Indoor |
| `anc_outdoors` | 户外 | Outdoor |
| `setting_cs_adaptive_noise_cancellation_n` | 自适应降噪 | Adaptive noise  / cancellation |
| `setting_cs_noise_cancellation_on` | 降噪开 | Noise cancellation on |
| `setting_cs_recite` | 背书 | Recitation |
| `setting_cs_online_courses` | 网课 | Online course |
| `setting_cs_music` | 音乐 | Music |
| `ambient_sound_off` | 环境声关 | 环境声关 |
| `microphone_sound_control_settings` | 麦克风音效操控设置 | Microphone Sound Effect Settings |
| `setting_cs_adaptive_noise_cancellation_short` | 自适应 | 自适应 |
| `setting_cs_broad_noise_cancellation` | 宽频降噪 | Broad noise cancellation |
| `setting_cs_low_noise_cancellation_n` | 轻度降噪 | Low noise  / cancellation |
| `setting_cs_low_noise_cancellation_ns` | 轻降噪 | Low noise cancellation |
| `setting_cs_noise_cancellation` | 降噪 | Noise cancellation |
| `setting_cs_noise_cancellation_control` | 降噪控制 | Noise cancellation control |
| `setting_cs_noise_cancellation_en` | 降噪 | Noise reduction |
| `setting_cs_normal_mode` | 标准 | Standard |
| `setting_cs_normal_mode_en` | 标准 | Normal mode |
| `setting_cs_sound_control` | 声音模式 | Sound control |
| `setting_cs_sound_control_jz` | 降噪模式 | Noise Control |
| `setting_cs_transparent` | 通透 | Transparency |
| `setting_cs_transparent_switcher` | 通透开关 | Transparency Mode |
| `wind_noise_cancel` | 抗风噪 | Wind reduction |

---

## 4. EQ 预设、场景模式与杜比音效文案

### 4.1 EQ 音效预设（共 29 条）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `setting_cs_classic_1` | 经典 | Classic |
| `clear_vocals` | 清晰人声 | Vocal |
| `setting_cs_customized_1` | 自定义 | Customized |
| `setting_cs_subwoofer` | 低音增强 | Bass boost |
| `setting_cs_treble_boost` | 高音增强 | Treble boost |
| `setting_cs_classic` | 纯正 | Classic |
| `setting_cs_dynamic` | 动感 | Dynamic |
| `setting_cs_music` | 音乐 | Music |
| `setting_cs_game` | 游戏 | Game |
| `setting_cs_movie` | 电影 | Movie |
| `setting_cs_wide_sound_field` | 宽域声场 | Wide Sound Field |
| `setting_cs_vocal` | 人声 | Vocal |
| `ai_magic_sound_title` | AI妙音 | AI Sound |
| `setting_cs_hifi_original` | HiFi 原音 | HiFi Original |
| `setting_cs_customized` | 发烧友 | Customized |
| `setting_cs_origin` | 原声 | Original |
| `setting_cs_spatial_audio_2` | 空间音效 | Spatial sound |
| `setting_cs_privacy_protection` | 隐私保护 | Privacy Protection |
| `bassoon` | 重低音 | Heavy bass |
| `setting_cs_monitor` | 监听 | Monitor |
| `setting_cs_ych` | 演唱会 | Concert |
| `setting_cs_jc` | 剧场 | Theatre |
| `setting_cs_hifi_xc` | HIFI现场 | HIFI live |
| `dolby_setting_imax` | 巨幕影院 | Theatre |
| `setting_cs_soft` | 柔和 | Soft |
| `setting_cs_diy` | DIY | DIY |
| `setting_eq_party` | 派对 | Party |
| `setting_cs_karaoke` | K歌 | Karaoke |
| `setting_cs_theatre` | 影院 | Movie |

### 4.2 场景模式 / 空间音效 / 学习模式（共 25 条）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `setting_cs_recite` | 背书 | Recitation |
| `setting_cs_online_courses` | 网课 | Online course |
| `setting_cs_music` | 音乐 | Music |
| `setting_cs_game` | 游戏 | Game |
| `setting_cs_sound_mode` | 场景模式 | Sound Modes |
| `setting_cs_game_off` | 游戏关 | Game mode off |
| `setting_cs_fps_pro` | FPS Pro | FPS Pro |
| `setting_cs_exclusive_tuning` | 专属调音 | Personalized Tuning |
| `sports` | 运动 | Sports |
| `setting_cs_book` | 听书 | Vocal |
| `setting_cs_theatre_game_mode` | 影院 | Theatre |
| `optimized_for_dolby_atmos` | Dolby Audio | Dolby Audio |
| `setting_cs_spatial_audio` | 空间音频 | Spatial audio |
| `setting_space_mode_lock` | 头部追踪关闭 | Head-tracking off |
| `setting_space_mode_follow` | 头部追踪打开 | Head-tracking on |
| `setting_cs_dubi` | 杜比音效 | Dolby Audio |
| `setting_cs_balance` | 均衡 | 均衡 |
| `setting_cs_fps` | FPS | FPS |
| `setting_cs_movie` | 电影 | Movie |
| `setting_cs_spatial_audio_2` | 空间音效 | Spatial sound |
| `setting_cs_classic_1` | 经典 | Classic |
| `sub_base` | 低音增强 | Bass boost |
| `earphone_return` | 耳返音效 | Sidetone Effect |
| `sound_avoidance_switch_title` | 耳返/避音开关 | Sidetone/Voice Isolation |
| `music` | 音乐 | Music |

### 4.3 杜比音效（Dolby Audio）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `dolby_setting_concert` | 演唱会 | Concert |
| `dolby_setting_music_hall` | 音乐厅 | Concert Hall |
| `dolby_setting_live_house` | Live House | Live House |
| `dolby_setting_imax` | 巨幕影院 | Theatre |

---

## 5. 按键 / 触控自定义动作文案（共 80 条）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `setting_cs_adaptive_short` | 自适应降噪 | Adaptive |
| `setting_cs_adaptive_noise_cancellation` | 自适应降噪 | Adaptive noise cancellation |
| `setting_cs_high_noise_cancellation` | 深度降噪 | High noise cancellation |
| `setting_cs_pause_or_play` | 播放/暂停 | Play/Pause |
| `setting_cs_previous_track` | 上一曲 | Previous track |
| `setting_cs_next_track` | 下一曲 | Next track |
| `setting_cs_game_mode` | 游戏模式 | Game mode |
| `setting_cs_voice_assistant_1` | 唤醒手机语音助手 | Voice assistant |
| `setting_cs_take_photo` | 拍照 | Take a photo |
| `setting_cs_neither` | 都不选择 | Neither |
| `setting_cs_reject_a_call` | 拒接来电 | Reject a call |
| `setting_cs_mute_un_mute_a_call` | 通话静音/非静音 | Mute/UnMute a call |
| `setting_cs_sound_control` | 声音模式 | Sound control |
| `setting_cs_noise_cancellation` | 降噪 | Noise cancellation |
| `setting_cs_ambient_sound` | 环境声 | Ambient sound |
| `setting_cs_noise_cancellation_off` | 降噪关 | Noise cancellation off |
| `setting_cs_volume_up` | 音量加 | Volume up |
| `setting_cs_volume_down` | 音量减 | Volume down |
| `setting_cs_sound_control_jz` | 降噪模式 | Noise Control |
| `setting_cs_noise_cancellation_mode` | 降噪模式 | Noise Control |
| `setting_cs_sound_mode` | 场景模式 | Sound Modes |
| `no_function` | 无功能 | None |
| `sound_effect_mode` | 音效模式 | Sound Modes |
| `setting_cs_earmuff_switch` | 耳套切换 | Earmuff switch |
| `scene_mode` | 场景模式 | Sound Modes |
| `setting_cs_voice_ai_assistant_1` | 唤醒AI助手 | Activate AI Assistant |
| `setting_cs_volume_up_case` | 音量加 | Volume up |
| `setting_cs_volume_up_symbol` | 音量加 | Volume up |
| `setting_cs_volume_down_case` | 音量减 | Volume down |
| `setting_cs_volume_down_symbol` | 音量减 | Volume down |
| `change_eq` | EQ切换 | Switch EQ |
| `setting_cs_slide_volume_off` | 滑动耳机调节音量关 | Slide volume control off |
| `setting_cs_slide_volume_on` | 滑动耳机调节音量开 | Slide volume control on |
| `control_setting_ai_assistant` | APP关闭唤醒手机语音助手 / APP打开唤醒漫问漫答 | APP关闭唤醒手机语音助手 / APP打开唤醒漫问漫答 |
| `setting_cs_voice_phone_assistant` | 唤醒手机语音助手 | Voice Assistant |
| `voice_man_wen_man_da` | 唤醒漫问漫答 | Activate EDIFIER Assistant |
| `voice_man_wen_man_da_foreground` | 唤醒漫问漫答（仅APP在前台可用） | 唤醒漫问漫答（仅APP在前台可用） |
| `setting_cs_music_game_dolby_audio` | 音乐/游戏/杜比音效 | Music/Game/Dolby Audio |
| `setting_cs_scene_switch` | 场景切换 | Music/game mode switch |
| `setting_cs_voice_ai_assistant_lingxi` | 灵犀AI助手 | 灵犀AI助手 |
| `setting_cs_noise_cancellation_control` | 降噪控制 | Noise cancellation control |
| `setting_cs_medium_noise_cancellation` | 舒适降噪 | Medium noise cancellation |
| `setting_cs_voice_enhancement` | 人声增强 | Voice enhancement |
| `setting_cs_wind_reduction` | 防风噪 | Wind reduction |
| `setting_cs_normal_mode` | 标准 | Standard |
| `setting_cs_sound_effects_and_game` | 声效与游戏 | Sound effects and game |
| `setting_cs_classic` | 纯正 | Classic |
| `setting_cs_dynamic` | 动感 | Dynamic |
| `setting_cs_surround_en` | 全景声 | Surround |
| `setting_cs_customized` | 发烧友 | Customized |
| `setting_cs_game` | 游戏 | Game |
| `long_press_settings` | 长按 | Press and hold |
| `short_press_setting` | 单击功能设置 | Single tap to... |
| `pinch_1` | 按压1下 | Single pinch |
| `light_tap_1` | 轻触1下 | Single tap |
| `single_click` | 单击 | Tap |
| `setting_cs_slide` | 滑动 | Slide |
| `long_tap_settings` | 长按 | Tap and hold |
| `long_pinch_settings` | 长按 | Pinch and hold |
| `tripleclick_setting` | 三击功能设置 | Triple tap to... |
| `pinch_3` | 按压3下 | Triple pinch |
| `light_tap_3` | 轻触3下 | Triple tap |
| `third_click` | 短按3下 | Triple press |
| `dbclick_setting` | 双击功能设置 | Double tap to... |
| `pinch_2` | 按压2下 | Double pinch |
| `light_tap_2` | 轻触2下 | Double tap |
| `double_click` | 短按2下 | Double press |
| `tripleclick` | 三击 | Triple Press |
| `dbclick` | 双击 | Double Tap |
| `control_settings` | 操控设置 | Control settings |
| `left_ear` | 左耳 | Left |
| `right_ear` | 右耳 | Right |
| `setting_cs_double_mode_switch` | 蓝牙2.4G双模式切换 | Bluetooth/2.4GHz Bluetooth mode switch |
| `setting_cs_bluetooth_key` | 蓝牙键 | Bluetooth key |
| `setting_cs_no_ear_distinction` | 不区分左右耳 | No left/right ear distinction |
| `setting_cs_voice_assistant` | 语音助手 | Voice assistant |
| `setting_cs_transparent_switcher` | 通透开关 | Transparency Mode |
| `setting_cs_light_switch` | 灯效切换 | Switch Light Effects |
| `setting_cs_power_play_tip` | 电量播报 | Announce battery level |
| `tap_sensitivity` | 敲击灵敏度 | Tap sensitivity |

---

## 6. 高清音频编码（LDAC / LHDC）档位与弹窗提示

### 6.1 `HDCodecData` 档位选项

| 编码样式类 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `HDCodecData$LdacStyle01` | `setting_disable_ldac` | 关闭LDAC | Disable LDAC |
| `HDCodecData$LdacStyle01` | `setting_44_or_48` | 44.1/48kHz采样率 | Sampling rate of 44.1/48kHz |
| `HDCodecData$LdacStyle01` | `setting_96k` | 96kHz采样率 | Sampling rate of 96kHz |
| `HDCodecData$LhdcStyle01` | `setting_disable_lhdc` | 关闭LHDC | Disable LHDC |
| `HDCodecData$LhdcStyle01` | `setting_48k` | 48kHz采样率 | Sampling rate of 48kHz |
| `HDCodecData$LhdcStyle01` | `setting_96k` | 96kHz采样率 | Sampling rate of 96kHz |
| `HDCodecData$LhdcStyle01` | `setting_192k` | 192kHz采样率 | Sampling rate of 192kHz |
| `HDCodecData$LhdcStyle02` | `setting_disable_lhdc` | 关闭LHDC | Disable LHDC |
| `HDCodecData$LhdcStyle02` | `setting_400k` | 400Kbps码流 | 400Kbps stream |
| `HDCodecData$LhdcStyle02` | `setting_500k` | 500Kbps码流 | 500Kbps stream |
| `HDCodecData$LhdcStyle02` | `setting_900k` | 900Kbps码流 | 900Kbps stream |
| `HDCodecData$LhdcStyle03` | `setting_disable_lhdc` | 关闭LHDC | Disable LHDC |
| `HDCodecData$LhdcStyle03` | `setting_44_or_48` | 44.1/48kHz采样率 | Sampling rate of 44.1/48kHz |
| `HDCodecData$LhdcStyle03` | `setting_96k` | 96kHz采样率 | Sampling rate of 96kHz |
| `HDCodecData$LhdcStyle04` | `setting_disable_lhdc` | 关闭LHDC | Disable LHDC |
| `HDCodecData$LhdcStyle04` | `setting_44_or_48` | 44.1/48kHz采样率 | Sampling rate of 44.1/48kHz |
| `HDCodecData$LhdcStyle04` | `setting_96k` | 96kHz采样率 | Sampling rate of 96kHz |
| `HDCodecData$LhdcStyle04` | `setting_192k` | 192kHz采样率 | Sampling rate of 192kHz |

### 6.2 `HDDescription` 切换提示

| 提示类型 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `HDDescription$ProductReconnect` | `save_setting_new` | 您的选项未保存，保存生效后产品将重连APP，请确认是否保存 | Settings are not saved. Once saved, the headphones will reconnect to the app. Please confirm. |
| `HDDescription$ProductReconnect` | `hd_operate_tip` | 产品即将重连APP | The product will reconnect to the app. |
| `HDDescription$ProductRepair` | `save_setting` | 您的选项未保存，保存生效后耳机将会进入蓝牙配对状态，请确认是否保存 | Your settings have not been saved. Once saved, the headphones will enter Bluetooth pairing mode. Please confirm. |
| `HDDescription$ProductRepair` | `hd_operate_tip_01` | 产品将会进入蓝牙配对状态 | The product will enter Bluetooth pairing mode. |
| `HDDescription$ProductRepairAndCloseMultiConnection` | `save_setting_5` | 您的选项未保存，保存生效后产品将会进入蓝牙配对状态，并暂时关闭双设备连接功能，请确认是否保存 | Settings are not saved. Once saved, the headphones will enter Bluetooth pairing mode and the dual-device connection will be temporarily disabled. Please confirm. |
| `HDDescription$ProductRepairAndCloseMultiConnection` | `hd_operate_tip_5` | 产品将会进入蓝牙配对状态，并暂时关闭双设备连接功能 | The product will enter Bluetooth pairing mode and the dual-device connection will be temporarily disabled. |

---

## 7. 提示音、定时关机、佩戴检测与震动

### 7.1 `Beep` 提示音控制项（16 项）

| `Beep` 控件子类 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `Beep$BluetoothSwitcher` | `beep_bt` | 蓝牙提示音 | Bluetooth connection |
| `Beep$ClickToneSwitcher` | `click_tone_switch` | 敲击提示音开关 | Tapping Prompt |
| `Beep$EarphoneVolumeProgress` | `voice_level_setting` | 耳机提示音量 | Prompt volume |
| `Beep$KidsPowerSoundSelector` | `beep_kids_power_sound_select` | 开关机提示音选择 | 开关机提示音选择 |
| `Beep$LightSwitcher` | `beep_sound_and_light` | 有声灯效提示音 | 有声灯效提示音 |
| `Beep$LowBatterySwitcher` | `beep_low_bat` | 低电量提示音 | Low battery |
| `Beep$MaxVolumeSwitcher` | `beep_bt_max` | 最大音量提示音 | Maximum prompt volume |
| `Beep$NewSkinTouchSwitcher` | `touch_new_skin_prompt` | 触控提示音开关 | Tapping Prompt |
| `Beep$PowerOnSwitcher` | `beep_start_up` | 开机提示音 | 开机提示音 |
| `Beep$PressPromptSwitcher` | `press_prompt` | 按压提示音开关 | Pressing Prompt |
| `Beep$SoundLightSwitcher` | `beep_sound_and_light` | 有声灯效提示音 | 有声灯效提示音 |
| `Beep$TapSwitcher` | `tapping_prompt` | 敲击提示音 | Tapping prompt |
| `Beep$ToneSwitcher` | `click_tone_switch` | 敲击提示音开关 | Tapping Prompt |
| `Beep$TouchSwitcher` | `new_skin_prompt` | 提示音开关 | 提示音开关 |
| `Beep$TwsSwitcher` | `beep_bt_tws` | TWS提示音 | TWS prompt |
| `Beep$VolumeProgress` | `prompt_voice_volume` | 提示音音量 | Prompt Volume |

### 7.2 提示音补充选项

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `menu_sound` | 提示音 | Prompt tone |
| `beep_common_series` | 普通提示音 | Default |
| `beep_miao_series` | "喵"系列提示音 | Cat's meow |
| `voice_level_setting` | 耳机提示音量 | Prompt volume |

### 7.3 定时关机选项（`getTimedShutdownOptions`）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `frame_timer_off` | 定时关机 | Shutdown timer |
| `timer_off` | 不开启 | Never |
| `timer_10` | 10分钟后 | In 10 minutes |
| `timer_20` | 20分钟后 | In 20 minutes |
| `timer_30` | 30分钟后 | In 30 minutes |
| `timer_1h` | 1小时后 | In 1 hour |
| `timer_2h` | 2小时后 | In 2 hours |
| `timer_3h` | 3小时后 | In 3 hours |
| `timer_5` | 5分钟后 | In 5 minutes |
| `timer_15` | 15分钟后 | In 15 minutes |
| `timer_90` | 1.5小时后 | In 1.5 hours |

### 7.4 佩戴检测选项（`getWearDetectionOptions`）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `menu_inear` | 佩戴检测 | Wearing  /  detection |
| `ear_detection_close` | 关闭音乐自动播放/暂停功能 | Disable wearing detection |
| `ear_detection_pause_and_play` | 摘下暂停音乐、戴上播放音乐 | Pause audio when earbuds are removed, play audio when inserted |
| `ear_detection_pause_and_no_action` | 摘下暂停音乐、戴上无动作 | Pause audio when earbuds are removed, no action when inserted |

### 7.5 震动设置（`getShakeOptions`）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `menu_shake` | 震动设置 | Vibration setting |
| `on_shake` | 开机时震动 | Vibrate when turned on |
| `off_shake` | 关机时震动 | Vibrate when turned off |
| `call_shake` | 来电时震动 | Vibrate when there are incoming calls |

---

## 8. 氛围灯效、麦克风音效、智能仓异常及其他

### 8.1 氛围灯效（`buildAmb*` / `getSmartLight`）

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `pure_color_static_light` | 纯色静光 | Static |
| `light_ambient_fwhx` | 氛围呼吸 | Breathing |
| `iridescence_tide` | 幻彩潮汐 | Rainbow |
| `light_color` | 光冷版 | Light |
| `deep_color` | 能量版 | Dark |
| `light_ambient_sgld` | 声光律动 | Sound and light |
| `energy_stacking` | 能量堆叠 | Stacked |
| `light_ambient_xcly` | 炫彩涟漪 | Glittering and colorful |
| `dazzling_resplendent` | 流光溢彩 | Glittering colors |
| `ambient_light_quantum_entanglement` | 量子纠缠 | 量子纠缠 |
| `double_star_convergence` | 双星汇聚 | Converged |
| `ambient_light` | 氛围灯 | Ambient light |
| `rainbow` | 彩虹 | Rainbow |
| `ambient_light_flowing_light` | 流光 | Flowing Light |
| `ambient_light_starry_sky` | 云涌 | Rolling Clouds |
| `ambient_light_lava` | 熔岩 | Lava |
| `ambient_light_starry_sky_real` | 星空 | Starry Sky |
| `ambient_light_radio_wave` | 电波 | Radio Waves |
| `ambient_light_light_trace` | 光痕 | Light Trails |
| `ambient_light_stellar_ring` | 星环 | Star Ring |
| `ambient_light_sea_rhyme` | 海韵 | Ocean Waves |
| `ambient_light_light_wheel` | 光轮 | Halo |
| `steady_on` | 常亮 | On |
| `breathing` | 呼吸 | Breathing |
| `ambient_light_switch` | 氛围灯开关 | Lighting |
| `gradient` | 渐变 | Gradient |
| `timer_off` | 不开启 | Never |
| `time_minute_unit` | %d分钟 | %d min |
| `time_5s` | 5秒 | 5s |
| `time_10s` | 10秒 | 10s |
| `time_20s` | 20秒 | 20s |
| `lighting` | 长亮 | On |
| `distance_far` | 远距离 | High |
| `distance_normal` | 普通 | General |
| `distance_nearly` | 近距离 | Low |
| `close` | 关闭 | OFF |
| `open` | 开启 | On |
| `smart_light_separation_wakeup` | 控制面板灯光隔空唤醒 | Lit by hand approach |
| `smart_light_lighting` | 控制面板灯光常亮 | On |

### 8.2 麦克风音效与录音风格

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `effect_ori` | 原音 | Original |
| `reverb` | 混响 | Reverb |
| `mic_sound_jx_sound` | 巨星音效 | Superstar |
| `mic_sound_ktv_sound` | KTV音效 | KTV |
| `mic_sound_zcyx` | 主持音效 | 主持音效 |
| `male_2_female` | 男变女 | 男变女 |
| `female_2_male` | 女变男 | 女变男 |
| `baby_effect` | 娃娃音效 | 娃娃音效 |
| `monster_effect` | 魔兽音效 | 魔兽音效 |
| `mic_sound_ys_sound` | 原声音效 | Original |
| `mic_sound_zy_sound` | 专业音效 | Singer |
| `mic_sound_yj_sound` | 演讲音效 | Speech |
| `mic_sound_jc_sound` | 剧场音效 | Theater |
| `mic_sound_sc_sound` | 说唱音效 | Rap |
| `mic_sound_my_sound` | 民谣音效 | Folk |

### 8.3 TF 卡 / 声道 / 时间校准 / 像素屏分类

| 资源 Key (`R.string`) | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|
| `pixel_type_clocks` | 时钟类 | Clocks |
| `pixel_type_gaming` | 游戏类 | Gaming |
| `pixel_type_work` | 打工类 | Work |
| `pixel_type_study` | 读书类 | Study |
| `pixel_type_cats` | 猫咪类 | Cats |
| `pixel_type_dogs` | 狗狗类 | Dogs |
| `pixel_type_buzzwords` | 热梗类 | Buzzwords |
| `pixel_type_cyberpunk` | 赛博类 | Cyberpunk |
| `pixel_type_spectrums` | 频谱类 | Spectrums |
| `pixel_bar_custom_scene` | 个性场景 | Scenarios |
| `time_tools` | 时间工具 | Time Tools |
| `pixel_bar_diy_space` | 自创空间 | Custom Content |
| `pixel_bar_music_visualization` | 音乐可视化 | Music Visualization |
| `channel_setting_config_6` | 主箱播放右声道，副箱播放左声道 | Active Speaker: Right channel |
| `channel_setting_config_7` | 主箱播放左声道，副箱播放右声道 | Active Speaker: Left channel |
| `channel_setting_config_4` | TWS立体声模式 | TWS立体声模式 |
| `channel_setting_config_5` | TWS串联模式 | TWS串联模式 |
| `channel_setting_config_1` | 混音模式（不区分左右声道） | Mixed channels |
| `channel_setting_config_2` | 前左声道+后右声道 | Front tweeter for left channel and rear for right |
| `channel_setting_config_3` | 前右声道+后左声道 | Front tweeter for right channel and rear for left |
| `setting_tf_play_mode_order` | 顺序播放 | Sequential |
| `setting_tf_play_mode_random` | 随机播放 | Shuffle |
| `time_calibration` | 时间校准 | Clock synchronization |
| `hour_12` | 12小时制 | 12-hour time |
| `hour_24` | 24小时制 | 24-hour time |

### 8.4 智能充电仓异常提示（`BoxException`）

| `BoxException` 子类 | 资源 Key | 官方中文 (`zh-CN`) | 官方英文 (`en`) |
|---|---|---|---|
| `BoxException$ExceptBoxOffline` | `box_offline_tips` | 充电仓已离线！ | Charging case offline |
| `BoxException$ExceptMeetDownloadProgress` | `box_except_common` | 充电仓功能占用中，请稍后再试 | Charging case is busy. Please try again later. |
| `BoxException$ExceptMwmdProgress` | `box_except_common` | 充电仓功能占用中，请稍后再试 | Charging case is busy. Please try again later. |
| `BoxException$ExceptRecording` | `box_except_common` | 充电仓功能占用中，请稍后再试 | Charging case is busy. Please try again later. |
| `BoxException$ExceptUpgradeProgress` | `box_except_common` | 充电仓功能占用中，请稍后再试 | Charging case is busy. Please try again later. |
| `BoxException$ExceptWakeupScreen` | `box_except_wakeup_screen` | 充电仓已锁屏，请亮屏解锁后再试 | Charging case locked. Unlock the screen and retry. |
