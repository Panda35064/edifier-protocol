# Edifier Connect v8.5.8 协议逆向全解与全量设备能力矩阵

> **分析对象**: `Edifier Connect v8.5.8` 与线上目录同步
> **数据规模**: `359` 款产品、`21` 个命名系列（含 `MR系列`/`K系列`）、`231` 条新版 `CommandIndex`（`0xEC` 195 条 + `0xED` 36 条，**0 条未解析**）、`29` 组旧模块独有指令、`34` 条充电仓 `BoxCommandIndex`、`0xD8` 能力位图 `p[0]..p[31]`（32 字节）
> **配套 JSON 数据集与校验脚本**（位于 `schema/`、`catalog/v1/` 与 `scripts/`）：
> - `catalog/v1/products.json` — 全量 359 款设备纯净配置目录
> - `catalog/v1/series.json` — 线上 21 个产品系列目录
> - `catalog/v1/ble_filters.json` — OUI 白名单、泛用 BLE UUID 过滤规则与安全前缀
> - `schema/command_index.json` — 231 条指令 + 130 个组包方法 + 69 个解包方法 + 759 个 Bean 字段
> - `schema/d8_capability_schema.json` — `0xD8` 响应逐字节/逐位解析规则
> - `schema/protocol_group_tables.json` — `ProtocolConfigurations`（66 方法）与 `lib_base.protocol`（44 个分组类）
> - `schema/device_category_matrix.json` — 359 款设备分类、21 系列全命名映射、协议/加密交叉表与 UI 路由
> - `scripts/validate_catalog.py` — 运行时目录契约、SHA-256 与 BLE UUID 护栏校验脚本

---

## 1. 核心结论：设备配置与协议是“联网下发”还是“本地打包”？

结论：**协议代码与功能映射表 100% 本地编译进 DEX；设备元数据“本地加密打包兜底 + 联网增量更新”双轨并行。**

| 层级 | 存储位置 | 运行时加载逻辑 | 离线可独立运行？ |
|---|---|---|---|
| **协议指令、分帧、加密、解包/组包** | `classes4.dex`、`classes5.dex` | 原生编译为 Kotlin/Java 字节码（含 `lib_edifier_aes`，**0 个 native `.so` 方法**） | **100% 是** |
| **功能位图 (`0xD8`) 与分组字典** | `DeviceFunctionQueryResponse`、`ProtocolConfigurations`、`com.edifier.lib_base.protocol.*` | 全部硬编码为 DEX switch 表与静态子类 | **100% 是** |
| **设备静态元数据 (`products_release.json`)** | `assets/products_release.json`（AES/CBC/PKCS5Padding 加密打包，1.17 MB，含 359 款设备） | `ProductManager.loadFromRemoteOrFallback()` 优先读本地 Room DB，冷启动回退解密 `assets/products_release.json`，并支持云端增量更新与本地加密缓存 | **是**（新上市未打包机型才需联网更新） |
| **XML `<connection-config>`** | `catalog/v1/products.json` 每条产品的 **`Note`** 字段 | `ProductConnectionConfigKt.parseConnectionConfigXml` 仅解析 `<protocol-version>` 与 `<encryption-method>` 两个标签（个别机型附带如 `<smart-talk>3</smart-talk>` 的额外标签） | **是** |
| **DCloud / UniMP** | `assets/data/dcloud_control.xml` (`appver 1.0`) | 仅用于 `UniShop` 商城小程序容器，**不参与任何耳机蓝牙协议控制** | 不需要 |
| **云端资源（非控制必需）** | 提示音包、图文说明书、OTA 固件、3D 渲染素材、充电仓表盘/宠物/时钟 | 由配套云端资源服务按机型下发（不参与蓝牙本地控制） | 可选（本地资源可替代） |

> [!NOTE]
> **目录核验说明**：当前 `catalog/v1/products.json`（359 款产品）与 `catalog/v1/series.json`（21 个产品系列，含 `series_id=25` **MR系列** 与 `series_id=26` **K系列**）已完成清洗与 `series_id` 全命名映射校准（见 5.3 节）。

---

## 2. 传输通道、分帧协议、加密体系、队列节拍与配对广播

### 2.1 多传输通道与 UUID
- **SPP (Classic RFCOMM)**：248 / 359 款设备配置标准自定义 UUID `EDF00000-EDFE-DFED-FEDF-EDFEDFEDFEDF`（其余 111 款为空，多为早期高通或 BLE/USB 机型）。
- **BLE GATT**：通过 `BLEManager` 管理；部分设备使用 `ProductServiceUuid` / `ProductSearchUuid` / `ProductReadUuid` / `ProductWriteUuid`。
- **DualBLE 充电仓双链路 (`DualBleCoordinator`)**：
  1. 主耳机连接后解析 `0xEC 0xD8` 的 `p[26]` bit 2 (`isSupportBoxBle`)。
  2. 若为 `true`，向主耳机发送查询 **`0xEC 0x19` (`ChargingCaseInfoQuery`)**。
  3. 响应 payload（≥8 字节）：`bytes[0..5]` 为 6 字节充电仓 MAC (`boxMac`)，`bytes[6..7]` 为 2 字节 `uuidFlag`。
  4. 调用 `BoxConnectManager.configure(boxMac, uuidFlag)` 建立独立充电仓 BLE 连接；充电仓协议帧格式与主耳机完全一致（`BoxCommandDecoder` 复用 V1/V2 帧长与 CRC）。
- **USB HID (`HidReportCodec` + `UsbProtocolInfo`)**：
  - 使用 Report ID **`0x2E`**（发包/分片）与 **`0x2F`**（收包），支持 `Usage Page = 0xFF00` 应用集合：`Usage == 1` 仅首包带 Report ID，`Usage == 2` 每包带 Report ID。
  - 包内直接承载标准 `0xAA / 0xBB` V2 协议帧（`frameOffset` 搜索 `0xBB 0xEC`）。
- **默认 MAC OUI 白名单** (`ProductHelper.DEFAULT_MAC_SEGMENT`)：
  `B4:E7:B3`, `5C:C6:E9`, `60:F4:3A`, `FC:E8:06`, `0C:AE:BD`, `64:68:76`, `CC:14:BC`, `08:F0:B6`, `C8:24:78`, `6C:16:29`, `58:F6:58`

### 2.2 帧格式（Protocol V1 vs V2）

| 枚举 | 定义 | 说明 |
|---|---|---|
| `CommandVersionCode` | `V1 = 1`, `V2 = 2` | `products_release.json` 中 `protocol-version` 对应值 |
| `CommandHeaderCode` | `SendHeader = 0xAA`, `ReceiveHeader = 0xBB`, `ReceiveHeaderOld = 0xCC` | 发送/接收帧头 |
| `CommandAppCode` | `EC_CODE = 0xEC` (`offset=0`), `ED_CODE = 0xED` (`offset=256`) | **重要**：内部 `CommandIndex >= 0x100` 的指令在线路上使用 `AppCode=0xED` 与 `wireCmd = index - 0x100` |
| `CommandSendAction` | `Allow(0)`, `Block(1)`, `Discard(2)`, `AllowSingle(3)` | 队列并发策略 |

- **V1 帧格式**（23 款早期设备）：
  - 发送：`[0xAA] [len = payload.len + 1] [cmd] [payload...] [sum16_hi] [sum16_lo]`
  - 接收：`[0xBB|0xCC] [len] [cmd] [payload...] [sum16_hi] [sum16_lo]`（总长度 = `len + 4`）
  - 校验和：**初始值 `0x2019` (8217)** + 除末 2 字节外所有字节之和，大端 16 位输出。
- **V2 帧格式**（243 款现代设备，主流）：
  - 发送：`[0xAA] [0xEC|0xED] [cmd & 0xFF] [len_hi] [len_lo] [payload_enc...] [sum8]`
  - 接收：`[0xBB|0xCC] [0xEC|0xED] [cmd] [len_hi] [len_lo] [payload_enc...] [sum8]`（总长度 = `len + 6`）
  - 校验和：**初始值 `0x00`** + 除末 1 字节外所有字节之和，取低 8 位 (`& 0xFF`)。

### 2.3 四种加密体系 (`product_connect.command.command_enum.EncryptionCode`)

| 枚举名 | `key`（配置值） | `value` | 实际算法与触发条件 | v8.5.8 产品库数量 |
|---|---:|---:|---|---:|
| `Default` | `0` (`0x00`) | `0` | 明文透传 | `179` (V1: 23, V2: 156) |
| `Encryption10` | `16` (`0x10`) | `165` (`0xA5`) | payload 逐字节异或 **`0xA5`**（注：`CommandCryptUtil` 里 `encryptPayload`/`decryptPayload` 命名互换，XOR 对称等价） | `87` (全为 V2) |
| `Encryption31` | `49` (`0x31`) | `0` | UUID 关联模式（`CommandManager` 维护 `encryption31SearchUUID` / `encryption31ServiceUUID`，用于特定扫描/回连兜底） | `0`（静态库未显式标注） |
| `Aes` | `174` (`0xAE`) | `0` | **纯 Kotlin/Java AES 会话加密**（`EDFAesSDK` + `AesClient` + `AesCrypto`，**无任何 `.so` 依赖**） | `0`（运行时动态触发，见下） |

**AES 握手流程 (`AesManager`, 仅在 `protocol == 2 && encryption == 0xAE` 时激活)**：
- 握手帧使用专用明文帧头 **`AA ED 24 <len_hi> <len_lo> <payload> <sum8>`**（对应 `CommandIndex.AesAuthentication = 0x124`）。
- 接收端过滤 `BB ED 24` 且总长 `39`（`0x27`）字节、`payload[0] == 2` 的设备响应，提取后续字节交由 `AesClient.handleEncryptedRandom()` 完成密钥协商。
- 密钥衍生使用 `SHA-1` 哈希串联握手双方随机数与内置常量材料，生成 `AES/CBC/PKCS5Padding` 会话 `key` (16B) 与 `iv` (16B)。
- 会话就绪 (`AesClient.isReady()`) 后，所有业务帧保留前 3 字节 `[Header, AppCode, Cmd]` 明文，仅对 `payload` 做 `encrypt`/`decrypt` 并重算 `[len_hi, len_lo]` 与 `sum8`。

> [!NOTE]
> `catalog/v1/products.json` 交叉统计：`pv=2, em=0` (`156`)、`pv=2, em=16` (`87`)、`pv=1, em=0` (`23`)、`pv=NONE, em=NONE` (`93`)。也就是说，现有 359 款静态库中**没有任何一款**硬编码启用 `0xAE` AES，移植主流头戴/TWS 时先实现明文 + `0xA5` XOR 即可覆盖 100% 现存已知配置机型，AES 框架可在第二阶段按需接入。

### 2.4 队列节拍与重传默认值 (`lib_edifier_device.bean.common.Command` & `CommandSendManager`)
- `isNeedResend` = **`true`**
- `maxResendTimes` = **`3`**
- `resendInterval` = **`300` ms**
- `sendDelay` = **`100` ms**
- `packageMaxLength` 默认 = **`512` 字节**（`CommandUnpackManager.packageOfSend` 自动分片）
- 特殊 `removeResend` 关联指令：`AppConnectionRecordClear`, `GestureLearning`, `VirtualSound`, `WifiSpeakerSong`

### 2.5 配对弹窗与电量对象 (`lib_pair_window` / `porch`)
- `PairBean`：`productName`, `productImageUrl`, `productImageResource`, `productAddress`, `productSearchUuid`, `productModel`, `isSingleHeadset`, `isSupportAppConnect`。
- `PowerBean`：`leftHeadsetPower`, `isLeftHeadsetOnline`, `rightHeadsetPower`, `isRightHeadsetOnline`, `boxPower`, `isBoxOnline`, `isSinglePower`, `isDoubleLeft`, `isDoubleRight`, `isSupportLpw`（低电量提示）及 L/R/Box 低电标志。
- `PorchDeviceScanner` 常量：单次 BLE 扫描窗口 `4000ms`、经典扫描 `12000ms`、速率限制重试 `30000ms`、零结果重启 `500ms`、设备失联超时 `15000ms`。

---

## 3. 全量协议指令接口总表

### 3.1 主指令表 — `AppCode = 0xEC`（共 195 条，100% 解析）

> [!NOTE]
> `CommandIndex` 数值由 `CommandIndex.<clinit>()` 静态解析，**231/231 零缺失**。下方“Parse 响应 Bean”列为自动化静态关联摘要：对于 `0x00..0x09` 等低数值指令，部分子命令 `switch` 枚举（如 `CustomEqGI*`、`WifiSpeakerSongControl$*`）与主操作码数值重合，准确请求/响应字段结构请以 `schema/command_index.json` 中 `commandParse` 主分支与 `beans` 字典为准。

| App | Wire | Full | 指令名 (`CommandIndex`) | Payload 构造方法 (摘要) | Parse 响应 Bean (摘要) |
|---|---|---|---|---|---|
| `0xEC` | `0x00` | `0x00` | `EC` | `-` | `WifiSpeakerSongControl, WifiSpeakerSongControl$Pause` |
| `0xEC` | `0x01` | `0x01` | `MusicTitle` | `-` | `AiChatResponseSchedulePush, AiChatScheduleData, AiChatScheduleOperationType, BassOutputLevel (+92)` |
| `0xEC` | `0x02` | `0x02` | `MusicArtist` | `-` | `AiChatScheduleOperationType, BassOutputLevel, BassOutputSettings$LowCutoff, CustomEqGI2Response (+36)` |
| `0xEC` | `0x03` | `0x03` | `VoiceControlQuery` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+30)` |
| `0xEC` | `0x04` | `0x04` | `VoiceControlSet` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+25)` |
| `0xEC` | `0x05` | `0x05` | `PromptToneVolumeQuery` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+23)` |
| `0xEC` | `0x06` | `0x06` | `PromptToneVolumeSet` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+24)` |
| `0xEC` | `0x07` | `0x07` | `ResetFactory` | `-` | `CustomEqGI7Response, CustomEqOption, FactoryResetResponse` |
| `0xEC` | `0x08` | `0x08` | `SceneQuery` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+21)` |
| `0xEC` | `0x09` | `0x09` | `SceneSet` | `-` | `CustomEqConfigBean, CustomEqGI10Response, CustomEqGI11Response, CustomEqGI12Response (+17)` |
| `0xEC` | `0x0C` | `0x0C` | `StarFlashAuthentication` | `-` | `CustomEqGICResponse, CustomEqOption, ParseErrorResponse, StarFlashAuthenticationResponse (+2)` |
| `0xEC` | `0x13` | `0x13` | `MljOtaUpgrade` | `-` | `CustomEqGI13Response, CustomEqOption, MljOtaUpgradeResponse` |
| `0xEC` | `0x16` | `0x16` | `DeviceExceptionReport` | `-` | `DeviceExceptionEqSceneMutexResponse, DeviceExceptionGeneralResponse, DeviceExceptionResponse, DeviceExceptionSceneSwitchMutexResponse` |
| `0xEC` | `0x17` | `0x17` | `CustomFileTransfer` | `-` | `CustomFileTransferResponse, ParseErrorResponse` |
| `0xEC` | `0x18` | `0x18` | `PhoneRecordAiIntercom` | `-` | `ParseErrorResponse, PhoneRecordAiIntercomResponse` |
| `0xEC` | `0x19` | `0x19` | `ChargingCaseInfoQuery` | `-` | `ChargingCaseInfoQueryResponse, ChargingCaseInfoQueryResponseOption$Failed, ChargingCaseInfoQueryResponseOption$Success, ParseErrorResponse` |
| `0xEC` | `0x1A` | `0x1A` | `AiIntercom` | `-` | `AiIntercomControlResponse, AiIntercomRecordState$Exception$InCall, AiIntercomRecordState$Exception$NoCall, AiIntercomRecordState$State$Continue (+4)` |
| `0xEC` | `0x1B` | `0x1B` | `PowerOnVolumeMemoryQuery` | `-` | `PowerOnVolumeMemoryQueryResponse, PowerOnVolumeMemorySetResponse, PowerOnVolumeRange, PowerOnVolumeRangeByPercent (+1)` |
| `0xEC` | `0x1C` | `0x1C` | `PowerOnVolumeMemorySet` | `-` | `PowerOnVolumeRange, PowerOnVolumeRangeByPercent, PowerOnVolumeSame` |
| `0xEC` | `0x1D` | `0x1D` | `TfCardPlayModeQuery` | `-` | `ParseErrorResponse, TfCardPlayModeOption, TfCardPlayModeQueryResponse, TfCardPlayModeSetResponse` |
| `0xEC` | `0x1E` | `0x1E` | `TfCardPlayModeSet` | `-` | `TfCardPlayModeOption` |
| `0xEC` | `0x1F` | `0x1F` | `PickupMicrophoneStateQuery` | `-` | `ParseErrorResponse, PickupMicrophoneStateOption, PickupMicrophoneStateQueryResponse, PickupMicrophoneStateSetResponse` |
| `0xEC` | `0x26` | `0x26` | `WearingFitDetectionStart` | `-` | `ParseErrorResponse, WearingFitDetectionStartResponse` |
| `0xEC` | `0x27` | `0x27` | `WearingFitDetectionEnd` | `-` | `ParseErrorResponse, WearingFitDetectionEndResponse` |
| `0xEC` | `0x2A` | `0x2A` | `PickupMicrophoneStateSet` | `-` | `PickupMicrophoneStateOption` |
| `0xEC` | `0x2B` | `0x2B` | `ScreenReset` | `-` | `ParseErrorResponse, ScreenResetOption, ScreenResetResponse` |
| `0xEC` | `0x2C` | `0x2C` | `LinkedPowerStateQuery` | `-` | `LinkedPowerStateQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x2D` | `0x2D` | `LinkedPowerStateSet` | `-` | `LinkedPowerStateSetResponse, ParseErrorResponse` |
| `0xEC` | `0x2E` | `0x2E` | `BodySensingControlQuery` | `-` | `BodySensingControlOption, BodySensingControlQueryResponse, BodySensingControlSetResponse, LhdcOption$Legacy (+3)` |
| `0xEC` | `0x2F` | `0x2F` | `BodySensingControlSet` | `-` | `BodySensingControlOption` |
| `0xEC` | `0x37` | `0x37` | `LhdcStateQuery` | `-` | `CmeiQueryResponse, LhdcOption$Legacy, LhdcOption$Quality, LhdcOption$Switch (+3)` |
| `0xEC` | `0x38` | `0x38` | `LhdcStateSet` | `-` | `LhdcOption$Legacy, LhdcOption$Quality, LhdcOption$Switch` |
| `0xEC` | `0x3A` | `0x3A` | `CmeiQuery` | `-` | `CmeiQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x3B` | `0x3B` | `SaiweiAuthentication` | `-` | `ParseErrorResponse, SaiweiAuthenticationOption, SaiweiAuthenticationResponse` |
| `0xEC` | `0x3C` | `0x3C` | `HeartRateWarningQuery` | `-` | `HeartRateWarningQueryResponse, HeartRateWarningSetResponse, HeartRateWarningThresholdOption` |
| `0xEC` | `0x3D` | `0x3D` | `HeartRateWarningSet` | `-` | `HeartRateWarningThresholdOption` |
| `0xEC` | `0x3E` | `0x3E` | `EqCompensationDetection` | `-` | `EqCompensationDetectionResponse, EqCompensationDetectionResult$Failed, EqCompensationDetectionResult$Success, ParseErrorResponse` |
| `0xEC` | `0x3F` | `0x3F` | `HeartBeatReport` | `-` | `HeartBeatReportResponse, MLJHeartBeatOption, NormalHeartBeatOption` |
| `0xEC` | `0x43` | `0x43` | `CustomEqQuery` | `-` | `CustomEqQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x44` | `0x44` | `CustomEqSet` | `-` | `CustomEqSetResponse, ParseErrorResponse` |
| `0xEC` | `0x45` | `0x45` | `CustomEqReset` | `-` | `CustomEqQueryResponse, CustomEqResetResponse, ParseErrorResponse` |
| `0xEC` | `0x46` | `0x46` | `CustomEqSwitch` | `-` | `CustomEqQueryResponse, CustomEqSwitchResponse, ParseErrorResponse` |
| `0xEC` | `0x47` | `0x47` | `CustomEqNameSet` | `-` | `CustomEqNameSetResponse` |
| `0xEC` | `0x48` | `0x48` | `LdacStateQuery` | `-` | `LdacStateQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x49` | `0x49` | `LdacStateSet` | `-` | `LdacStateSetResponse, ParseErrorResponse` |
| `0xEC` | `0x4A` | `0x4A` | `BlacklistQuery` | `-` | `BlacklistQueryResponse, BlacklistRecord` |
| `0xEC` | `0x4B` | `0x4B` | `BlacklistAdd` | `-` | `BlacklistAddResponse` |
| `0xEC` | `0x4C` | `0x4C` | `BlacklistDelete` | `-` | `BlacklistDeleteResponse` |
| `0xEC` | `0x4D` | `0x4D` | `InEarMonitorVolumeQuery` | `-` | `EarCushionOption, InEarMonitorVolumeOption, InEarMonitorVolumeQueryResponse, InEarMonitorVolumeSetResponse (+1)` |
| `0xEC` | `0x4E` | `0x4E` | `InEarMonitorVolumeSet` | `-` | `InEarMonitorVolumeOption` |
| `0xEC` | `0x50` | `0x50` | `PlayInfoControl` | `-` | `PlayInfoResponse` |
| `0xEC` | `0x5A` | `0x5A` | `EarCushionQuery` | `-` | `EarCushionOption, EarCushionQueryResponse, EarCushionSetResponse, ParseErrorResponse (+1)` |
| `0xEC` | `0x5B` | `0x5B` | `EarCushionSet` | `-` | `EarCushionOption` |
| `0xEC` | `0x5C` | `0x5C` | `WindNoiseReductionQuery` | `-` | `ParseErrorResponse, WindNoiseReductionQueryResponse` |
| `0xEC` | `0x5D` | `0x5D` | `WindNoiseReductionSet` | `-` | `ParseErrorResponse, WindNoiseReductionSetResponse` |
| `0xEC` | `0x5F` | `0x5F` | `ProductLightColorQuery` | `-` | `ParseErrorResponse, ProductLightColorOption, ProductLightColorQueryResponse, ProductLightColorQueryResult$Success` |
| `0xEC` | `0x60` | `0x60` | `ProductLightColorSet` | `-` | `ParseErrorResponse, ProductLightColorSetResponse` |
| `0xEC` | `0x61` | `0x61` | `InputSourceQuery` | `-` | `AudioChannelConfigQueryResponse, InputSourceQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x62` | `0x62` | `InputSourceSet` | `-` | `InputSourceSetResponse` |
| `0xEC` | `0x63` | `0x63` | `AirLeakDetectionStart` | `-` | `AirLeakDetectionStartResponse, ParseErrorResponse` |
| `0xEC` | `0x64` | `0x64` | `AirLeakDetectionEnd` | `-` | `AirLeakDetectionEndResponse, ParseErrorResponse` |
| `0xEC` | `0x65` | `0x65` | `UsbDeviceInfoQuery` | `-` | `ParseErrorResponse, UsbDeviceInfoQueryResponse` |
| `0xEC` | `0x66` | `0x66` | `VolumeQuery` | `-` | `VolumeQueryResponse` |
| `0xEC` | `0x67` | `0x67` | `VolumeSet` | `-` | `VolumeSetResponse` |
| `0xEC` | `0x68` | `0x68` | `PhoneAudioCodecQuery` | `-` | `PhoneAudioCodecQueryResponse` |
| `0xEC` | `0x69` | `0x69` | `AmbientLightTimerQuery` | `-` | `AmbientLightTimerOption$Configured, AmbientLightTimerOption$Minutes, AmbientLightTimerQueryResponse, AmbientLightTimerSetResponse (+1)` |
| `0xEC` | `0x6A` | `0x6A` | `AmbientLightQuery` | `-` | `AmbientLightBean, AmbientLightColor, AmbientLightColorFixed, AmbientLightOption (+4)` |
| `0xEC` | `0x6B` | `0x6B` | `AmbientLightSet` | `-` | `AmbientLightBean, AmbientLightColor, AmbientLightColorFixed, AmbientLightOption (+2)` |
| `0xEC` | `0x6C` | `0x6C` | `SoundFieldSpatializationQuery` | `-` | `ParseErrorResponse, SoundFieldSpatializationQueryResponse, SoundFieldSpatializationSetResponse` |
| `0xEC` | `0x6D` | `0x6D` | `SoundFieldSpatializationSet` | `-` | `-` |
| `0xEC` | `0x6E` | `0x6E` | `BuiltInPromptToneQuery` | `-` | `BuiltInPromptToneQueryResponse, BuiltInPromptToneRestoreResponse, BuiltInPromptToneResult$Success, BuiltInPromptToneSetResponse (+1)` |
| `0xEC` | `0x6F` | `0x6F` | `BuiltInPromptToneSet` | `-` | `BuiltInPromptToneRestoreResponse, BuiltInPromptToneResult$Success, BuiltInPromptToneSetResponse, ParseErrorResponse` |
| `0xEC` | `0x70` | `0x70` | `AmbientLightTimerSet` | `-` | `AmbientLightTimerOption$Configured, AmbientLightTimerOption$Minutes` |
| `0xEC` | `0x71` | `0x71` | `BuiltInPromptToneRestore` | `-` | `BuiltInPromptToneResult$Success` |
| `0xEC` | `0x72` | `0x72` | `AmbientLightReset` | `-` | `AmbientLightBean, AmbientLightColor, AmbientLightColorFixed, AmbientLightOption (+3)` |
| `0xEC` | `0x73` | `0x73` | `HearingProtectionQuery` | `-` | `HearingProtectionQueryResponse, HearingProtectionSetResponse, ParseErrorResponse` |
| `0xEC` | `0x74` | `0x74` | `HearingProtectionSet` | `-` | `ParseErrorResponse` |
| `0xEC` | `0x75` | `0x75` | `MeetingRecordingControl` | `-` | `-` |
| `0xEC` | `0x76` | `0x76` | `MeetingRecordingWakeup` | `-` | `MeetingRecordingWakeupResponse, ParseErrorResponse` |
| `0xEC` | `0x77` | `0x77` | `TimeCalibration` | `-` | `TimeCalibrationResponse` |
| `0xEC` | `0x78` | `0x78` | `CustomLightEffectQuery` | `-` | `CustomLightEffectQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x79` | `0x79` | `CustomLightEffectTransferPrepare` | `-` | `-` |
| `0xEC` | `0x7A` | `0x7A` | `CustomLightEffectTransferData` | `-` | `CustomLightEffectTransferDataResponse, ParseErrorResponse` |
| `0xEC` | `0x7B` | `0x7B` | `CustomLightEffectTransferComplete` | `-` | `-` |
| `0xEC` | `0x7C` | `0x7C` | `MultipointConnectionStateQuery` | `-` | `MultipointConnectionStateQueryResponse, MultipointConnectionStateSetResponse, ParseErrorResponse` |
| `0xEC` | `0x7D` | `0x7D` | `MultipointConnectionStateSet` | `-` | `-` |
| `0xEC` | `0x7E` | `0x7E` | `FastChargeReportSwitch` | `-` | `-` |
| `0xEC` | `0x7F` | `0x7F` | `BalancedNoiseCancellationQuery` | `-` | `-` |
| `0xEC` | `0x81` | `0x81` | `LearningSceneQuery` | `-` | `LearningSceneQueryResponse, LearningSceneSetResponse, ParseErrorResponse` |
| `0xEC` | `0x82` | `0x82` | `LearningSceneSet` | `-` | `-` |
| `0xEC` | `0x83` | `0x83` | `BalancedNoiseCancellationSet` | `-` | `-` |
| `0xEC` | `0x84` | `0x84` | `SmartLightStateQuery` | `-` | `AmbientLightSwitchOption, AutoDimmingLightOption, ControlPanelLightOption, LightTimerOption (+4)` |
| `0xEC` | `0x85` | `0x85` | `SmartLightStateSet` | `-` | `AmbientLightSwitchOption, AutoDimmingLightOption, ControlPanelLightOption, LightTimerOption (+2)` |
| `0xEC` | `0x86` | `0x86` | `DevicePromptToneQuery` | `-` | `DevicePromptToneQueryResponse` |
| `0xEC` | `0x87` | `0x87` | `DevicePromptToneSet` | `-` | `DevicePromptToneSetResponse` |
| `0xEC` | `0x88` | `0x88` | `DevicePromptToneTransferPrepare` | `-` | `DevicePromptToneTransferPrepareResponse, ParseErrorResponse` |
| `0xEC` | `0x89` | `0x89` | `DevicePromptToneTransferData` | `-` | `DevicePromptToneTransferDataResponse, ParseErrorResponse` |
| `0xEC` | `0x8A` | `0x8A` | `DevicePromptToneTransferComplete` | `-` | `DevicePromptToneTransferCompleteResponse, ParseErrorResponse` |
| `0xEC` | `0x8B` | `0x8B` | `AppInfoActiveQuery` | `-` | `AppInfoActiveQueryResponse` |
| `0xEC` | `0x8C` | `0x8C` | `DeviceDataReport` | `-` | `DeviceDataReportResponse, DeviceFastChargeReport, DeviceVoltageCurrentReport, FastChargeInfo (+1)` |
| `0xEC` | `0x8D` | `0x8D` | `HeadCalibration` | `-` | `HeadCalibrationResponse` |
| `0xEC` | `0x8E` | `0x8E` | `HeadTracking` | `-` | `HeadTrackingResponse` |
| `0xEC` | `0x8F` | `0x8F` | `LightStatusQuery` | `-` | `LightStatusQueryResponse, LightStatusSetResponse, NoAudioSourceLightOption` |
| `0xEC` | `0x90` | `0x90` | `LightStatusSet` | `-` | `NoAudioSourceLightOption` |
| `0xEC` | `0x91` | `0x91` | `HighDefinitionAudioCodecQuery` | `-` | `HighDefinitionAudioCodecQueryResponse, ParseErrorResponse` |
| `0xEC` | `0x92` | `0x92` | `HighDefinitionAudioCodecSet` | `-` | `HighDefinitionAudioCodecSetResponse, ParseErrorResponse` |
| `0xEC` | `0x93` | `0x93` | `WifiStateQuery` | `-` | `ParseErrorResponse, WifiStateInfo$ConnectFailed, WifiStateInfo$ConnectedAirPlay, WifiStateInfo$ConnectedS300 (+1)` |
| `0xEC` | `0x94` | `0x94` | `NearbyWifiQuery` | `-` | `NearbyWifiInfo, NearbyWifiQueryResponse` |
| `0xEC` | `0x95` | `0x95` | `WifiProvisioning` | `-` | `-` |
| `0xEC` | `0x96` | `0x96` | `AirPlayNameQuery` | `-` | `AirPlayNameQueryResponse` |
| `0xEC` | `0x97` | `0x97` | `AirPlayNameSet` | `-` | `AirPlayNameSetResponse` |
| `0xEC` | `0x98` | `0x98` | `PickupLightEffectSwitchQuery` | `-` | `-` |
| `0xEC` | `0x99` | `0x99` | `PickupLightEffectSwitchSet` | `-` | `-` |
| `0xEC` | `0x9A` | `0x9A` | `PickupLightEffectQuery` | `-` | `ParseErrorResponse, PickupLightEffectQueryResponse` |
| `0xEC` | `0x9B` | `0x9B` | `PcStateAndPickupLightEffect` | `-` | `ParseErrorResponse, PcStateAndPickupLightEffectResponse, PcStateAndPickupLightEffectResponseResult$PcState, PcStateAndPickupLightEffectResponseResult$PickupLightEffect` |
| `0xEC` | `0x9C` | `0x9C` | `PickupLightEffectReset` | `-` | `ParseErrorResponse, PickupLightEffectResetResponse` |
| `0xEC` | `0xA0` | `0xA0` | `FmStateQuery` | `-` | `FmControlResponse, FmStateQueryResponse, ParseErrorResponse` |
| `0xEC` | `0xA1` | `0xA1` | `FmControl` | `-` | `-` |
| `0xEC` | `0xA2` | `0xA2` | `FmSearchCacheQuery` | `-` | `FmSearchCacheQueryResponse, ParseErrorResponse` |
| `0xEC` | `0xA3` | `0xA3` | `FmFavoritesQuery` | `-` | `FmFavoritesOption, FmFavoritesQueryResponse, ParseErrorResponse` |
| `0xEC` | `0xA4` | `0xA4` | `FmFavoritesSet` | `-` | `-` |
| `0xEC` | `0xA9` | `0xA9` | `DongleStateQuery` | `-` | `DongleStateQueryResponse, ParseErrorResponse` |
| `0xEC` | `0xAA` | `0xAA` | `DonglePairing` | `-` | `DonglePairingResponse, ParseErrorResponse` |
| `0xEC` | `0xAB` | `0xAB` | `HealthyUsageReminderQuery` | `-` | `HealthyUsageReminderQueryResponse, HealthyUsageReminderSetResponse, ParseErrorResponse` |
| `0xEC` | `0xAC` | `0xAC` | `HealthyUsageReminderSet` | `-` | `ParseErrorResponse` |
| `0xEC` | `0xAD` | `0xAD` | `PairingRecordQuery` | `-` | `PairingRecord, PairingRecordQueryResponse` |
| `0xEC` | `0xAE` | `0xAE` | `PairingDeviceConnect` | `-` | `PairingDeviceConnectResponse` |
| `0xEC` | `0xAF` | `0xAF` | `PairingDeviceDisconnect` | `-` | `PairingDeviceDisconnectResponse` |
| `0xEC` | `0xB0` | `0xB0` | `PairingDeviceDelete` | `-` | `PairingDeviceDeleteResponse` |
| `0xEC` | `0xB1` | `0xB1` | `EnergySavingModeQuery` | `-` | `-` |
| `0xEC` | `0xB2` | `0xB2` | `EnergySavingModeSet` | `-` | `-` |
| `0xEC` | `0xB3` | `0xB3` | `MicrophoneSwitchQuery` | `-` | `MicrophoneSwitchQueryResponse` |
| `0xEC` | `0xB4` | `0xB4` | `MicrophoneSwitchSet` | `-` | `MicrophoneSwitchSetResponse` |
| `0xEC` | `0xB5` | `0xB5` | `TwsSeriesQuery` | `-` | `BassVolumeQueryResponse, ParseErrorResponse, TwsSeriesOption, TwsSeriesQueryResponse (+1)` |
| `0xEC` | `0xB6` | `0xB6` | `TwsSeriesSet` | `-` | `TwsSeriesOption` |
| `0xEC` | `0xB8` | `0xB8` | `PromptToneLanguageSet` | `-` | `DeviceStateOptionSingleSpeaker, DeviceStateOptionSpeakerWithMicrophone, DeviceStateOptionTwsEarphone, DeviceStateOptionTwsSpeaker (+5)` |
| `0xEC` | `0xB9` | `0xB9` | `PromptToneLanguageQuery` | `-` | `ParseErrorResponse, PromptToneLanguageBuiltInOption, PromptToneLanguageQueryResponse` |
| `0xEC` | `0xBB` | `0xBB` | `AudioChannelConfigQuery` | `-` | `AudioChannelConfigQueryResponse` |
| `0xEC` | `0xBC` | `0xBC` | `AudioChannelConfigSet` | `-` | `AudioChannelConfigSetResponse` |
| `0xEC` | `0xBD` | `0xBD` | `DongleBinding` | `-` | `-` |
| `0xEC` | `0xBE` | `0xBE` | `BassVolumeQuery` | `-` | `BassVolumeQueryResponse, ParseErrorResponse` |
| `0xEC` | `0xBF` | `0xBF` | `BassVolumeSet` | `-` | `-` |
| `0xEC` | `0xC0` | `0xC0` | `HeadphoneInsertionQuery` | `-` | `-` |
| `0xEC` | `0xC1` | `0xC1` | `AncSet` | `-` | `-` |
| `0xEC` | `0xC2` | `0xC2` | `AvrcpControl` | `-` | `-` |
| `0xEC` | `0xC3` | `0xC3` | `A2dpStateQuery` | `-` | `A2dpStateQueryResponse` |
| `0xEC` | `0xC4` | `0xC4` | `EqSet` | `-` | `EqSetResponse` |
| `0xEC` | `0xC5` | `0xC5` | `A2dpVolumeLevelQuery` | `-` | `A2dpVolumeLevelQueryResponse` |
| `0xEC` | `0xC6` | `0xC6` | `VersionQuery` | `-` | `SoftwareVersionQueryResponse` |
| `0xEC` | `0xC7` | `0xC7` | `PairingRecordClear` | `-` | `PairingRecordClearResponse` |
| `0xEC` | `0xC8` | `0xC8` | `BluetoothAddressQuery` | `-` | `BluetoothAddressQueryResponse` |
| `0xEC` | `0xC9` | `0xC9` | `BluetoothNameQuery` | `-` | `BluetoothNameQueryResponse` |
| `0xEC` | `0xCA` | `0xCA` | `BluetoothNameSet` | `-` | `BluetoothNameSetResponse` |
| `0xEC` | `0xCB` | `0xCB` | `StarFlashFunction` | `-` | `ParseErrorResponse, StarFlashFunctionResponse, StarFlashFunctionResponseOption$Query, StarFlashFunctionResponseOption$Set` |
| `0xEC` | `0xCC` | `0xCC` | `AncQuery` | `-` | `AncQueryResponse, AncSetResponse` |
| `0xEC` | `0xCD` | `0xCD` | `DisconnectBluetooth` | `-` | `A2dpDisconnectResponse` |
| `0xEC` | `0xCE` | `0xCE` | `PowerOff` | `-` | `PowerOffResponse` |
| `0xEC` | `0xCF` | `0xCF` | `Repair` | `-` | `EnterPairingResponse` |
| `0xEC` | `0xD0` | `0xD0` | `BatteryQuery` | `-` | `BatteryQueryResponse` |
| `0xEC` | `0xD1` | `0xD1` | `AutoPowerOffSet` | `-` | `AutoPowerOffSetResponse` |
| `0xEC` | `0xD2` | `0xD2` | `AutoPowerOffCancel` | `-` | `AutoPowerOffCancelResponse` |
| `0xEC` | `0xD3` | `0xD3` | `AutoPowerOffQuery` | `-` | `AutoPowerOffQueryResponse` |
| `0xEC` | `0xD5` | `0xD5` | `EqQuery` | `-` | `EqCalibrationGame, EqCalibrationMR5, EqCalibrationNormal, EqQueryResponse` |
| `0xEC` | `0xD6` | `0xD6` | `NoAudioSourceAutoPowerOffEnableSet` | `-` | `NoAudioSourceAutoPowerOffEnableSetResponse` |
| `0xEC` | `0xD7` | `0xD7` | `NoAudioSourceAutoPowerOffEnableQuery` | `-` | `NoAudioSourceAutoPowerOffEnableQueryResponse` |
| `0xEC` | `0xD8` | `0xD8` | `DeviceFunctionQuery` | `-` | `DeviceFunctionQueryResponse` |
| `0xEC` | `0xD9` | `0xD9` | `VibrationSet` | `-` | `-` |
| `0xEC` | `0xDA` | `0xDA` | `VibrationApp` | `-` | `-` |
| `0xEC` | `0xE1` | `0xE1` | `BloodOxygenDetectionSet` | `-` | `-` |
| `0xEC` | `0xE2` | `0xE2` | `BloodOxygenQuery` | `-` | `ParseErrorResponse` |
| `0xEC` | `0xE3` | `0xE3` | `AmbientLightPacket` | `-` | `AmbientLightPacketResponse, ParseErrorResponse` |
| `0xEC` | `0xE7` | `0xE7` | `DeviceTextQuery` | `-` | `ParseErrorResponse` |
| `0xEC` | `0xE8` | `0xE8` | `DeviceTextSet` | `-` | `-` |
| `0xEC` | `0xE9` | `0xE9` | `SmartWearQuery` | `-` | `ParseErrorResponse, SmartWearQueryResponse, SmartWearSetResponse` |
| `0xEC` | `0xEA` | `0xEA` | `SmartWearSet` | `-` | `-` |
| `0xEC` | `0xEB` | `0xEB` | `HostDataInteraction` | `-` | `HostDataInteractionResponse` |
| `0xEC` | `0xEC` | `0xEC` | `MicrophoneStateQuery` | `-` | `DualMicrophoneIndependentEchoStateOption, DualMicrophoneSharedEchoStateOption, MicrophoneSoundEffectStateOption, MicrophoneStateQueryResponse (+3)` |
| `0xEC` | `0xED` | `0xED` | `MicrophoneStateSet` | `-` | `DualMicrophoneIndependentEchoStateOption, DualMicrophoneSharedEchoStateOption, MicrophoneSoundEffectStateOption, SingleMicrophoneStateOption` |
| `0xEC` | `0xEE` | `0xEE` | `PixelScreenStateQuery` | `-` | `-` |
| `0xEC` | `0xEF` | `0xEF` | `PixelScreenStateSet` | `-` | `PixelAbyssSetResponse, PixelHaloPixelBarAiSetResponse, PixelHaloPixelBarSetResponse, PixelNewCyberSetResponse` |
| `0xEC` | `0xF0` | `0xF0` | `TapQuery` | `-` | `ControlFunction$NormalFunction, ControlQueryResponse, ControlSetResponse` |
| `0xEC` | `0xF1` | `0xF1` | `TapSet` | `-` | `ControlFunction$NormalFunction` |
| `0xEC` | `0xF2` | `0xF2` | `DeviceStateQuery` | `-` | `-` |
| `0xEC` | `0xF3` | `0xF3` | `SportControl` | `-` | `ParseErrorResponse, SportControlResponse, StepCountQueryResponse` |
| `0xEC` | `0xF4` | `0xF4` | `StepCountQuery` | `-` | `-` |
| `0xEC` | `0xF5` | `0xF5` | `HeartRateDetectionSet` | `-` | `-` |
| `0xEC` | `0xF6` | `0xF6` | `HeartRateQuery` | `-` | `ParseErrorResponse` |
| `0xEC` | `0xF7` | `0xF7` | `LegacyLedQuery` | `-` | `-` |
| `0xEC` | `0xF8` | `0xF8` | `LegacyLedSet` | `-` | `-` |
| `0xEC` | `0xF9` | `0xF9` | `LegacyPromptToneQuery` | `-` | `-` |
| `0xEC` | `0xFA` | `0xFA` | `LegacyPromptToneSet` | `-` | `-` |
| `0xEC` | `0xFB` | `0xFB` | `InEarDetectionQuery` | `-` | `InEarDetectionQueryResponse, InEarDetectionSetResponse` |
| `0xEC` | `0xFC` | `0xFC` | `InEarDetectionSet` | `-` | `-` |
| `0xEC` | `0xFD` | `0xFD` | `TapSensitivityQuery` | `-` | `TapSensitivityDataTypeOption, TapSensitivityDataTypeRange, TapSensitivityQueryResponse, TapSensitivitySetResponse` |
| `0xEC` | `0xFE` | `0xFE` | `TapSensitivitySet` | `-` | `TapSensitivityDataTypeOption, TapSensitivityDataTypeRange` |

### 3.2 扩展指令表 — `AppCode = 0xED`（共 36 条，100% 解析）

| App | Wire | Full | 指令名 (`CommandIndex`) | Payload 构造方法 (摘要) | Parse 响应 Bean (摘要) |
|---|---|---|---|---|---|
| `0xED` | `0x00` | `0x100` | `ED` | `-` | `-` |
| `0xED` | `0x01` | `0x101` | `ScreenStateQuery` | `-` | `CustomizeOptionCanvas, CustomizeTextLayoutOption, CustomizeTextModeOption, CustomizeTextModeOption$DynamicTextOption (+16)` |
| `0xED` | `0x02` | `0x102` | `ScreenStateSet` | `-` | `ImageCarouselResponse, LyricComboResponse, PixelCountdownOption, PixelCountdownTimerOption (+6)` |
| `0xED` | `0x03` | `0x103` | `ScreenWallpaperSet` | `-` | `ScreenWallpaperSetResponse, WallpaperAddResponse, WallpaperDeleteResponse, WallpaperHomeSetResponse (+5)` |
| `0xED` | `0x04` | `0x104` | `MicSensitivityQuery` | `-` | `MicSensitivityOption, MicSensitivityQueryResponse, MicSensitivitySetResponse, ParseErrorResponse` |
| `0xED` | `0x05` | `0x105` | `MicSensitivitySet` | `-` | `MicSensitivityOption` |
| `0xED` | `0x06` | `0x106` | `PowerSavingModeQuery` | `-` | `ParseErrorResponse, PowerSavingModeOption, PowerSavingModeQueryResponse, PowerSavingModeSetResponse` |
| `0xED` | `0x07` | `0x107` | `PowerSavingModeSet` | `-` | `PowerSavingModeOption` |
| `0xED` | `0x08` | `0x108` | `HotNewsSettingsQuery` | `-` | `HotNewsSettingsOption, HotNewsSettingsQueryResponse, ParseErrorResponse` |
| `0xED` | `0x09` | `0x109` | `HotNewsSettingsSet` | `-` | `HotNewsSettingsSetResponse, ParseErrorResponse` |
| `0xED` | `0x0A` | `0x10A` | `HotNewsHistoryQuery` | `-` | `-` |
| `0xED` | `0x0B` | `0x10B` | `HotNewsHistoryClear` | `-` | `HotNewsHistoryClearResponse, ParseErrorResponse` |
| `0xED` | `0x0D` | `0x10D` | `AiAgentQuery` | `-` | `AiAgentQueryResponse, AiAgentRoleOption, AiAgentVoiceInteractionOption` |
| `0xED` | `0x0E` | `0x10E` | `AiAgentSet` | `-` | `AiAgentSetResponse` |
| `0xED` | `0x0F` | `0x10F` | `AiChat` | `-` | `AiChatMessage, AiChatResponse, AiChatResponseChatPush, AiChatResponseChatSend (+3)` |
| `0xED` | `0x10` | `0x110` | `DeviceCustomFile` | `-` | `-` |
| `0xED` | `0x11` | `0x111` | `DolbyAudioQuery` | `-` | `BluetoothAddressQueryResponse, DolbyAudioOption, DolbyAudioQueryResponse, DolbyAudioSetResponse (+3)` |
| `0xED` | `0x12` | `0x112` | `DolbyAudioSet` | `-` | `DolbyAudioOption` |
| `0xED` | `0x13` | `0x113` | `BassOutputQuery` | `-` | `BassOutputQueryResponse, BassOutputSetResponse, ParseErrorResponse` |
| `0xED` | `0x14` | `0x114` | `BassOutputSet` | `-` | `ParseErrorResponse` |
| `0xED` | `0x15` | `0x115` | `VitalSignsSupportedTypesQuery` | `-` | `DataModuleMask, ParseErrorResponse, ReportInterval, VitalSignsSupportedTypesQueryResponse` |
| `0xED` | `0x16` | `0x116` | `VitalSignsDataReturnSwitch` | `-` | `ParseErrorResponse, VitalSignsDataReturnSwitchResponse` |
| `0xED` | `0x17` | `0x117` | `VitalSignsReport` | `-` | `AccelerationData, BloodOxygenData, DataModuleMask, FactoryCalibrationData (+6)` |
| `0xED` | `0x18` | `0x118` | `EqualLoudnessQuery` | `-` | `EqualLoudnessOptionSwitch, EqualLoudnessQueryResponse, EqualLoudnessSetResponse, ParseErrorResponse` |
| `0xED` | `0x19` | `0x119` | `EqualLoudnessSet` | `-` | `EqualLoudnessOptionSwitch` |
| `0xED` | `0x1A` | `0x11A` | `DeviceAuthorization` | `-` | `DeviceAuthorizationOptionResponse$Authorize, DeviceAuthorizationOptionResponse$Query, DeviceAuthorizationOptionResponse$Revoke, DeviceAuthorizationResponse (+1)` |
| `0xED` | `0x1B` | `0x11B` | `LearningStatusQuery` | `-` | `LearningStatusParentControlSetResult, LearningStatusQueryResponse, LearningStatusSoundPressure, ParseErrorResponse` |
| `0xED` | `0x1C` | `0x11C` | `GestureLearning` | `-` | `GestureLearningResponse, GestureLearningResponseOption$LearningResult, GestureLearningResponseOption$SceneState, ParseErrorResponse` |
| `0xED` | `0x1D` | `0x11D` | `ButtonCommandTriggerConfig` | `-` | `ButtonCommandTriggerConfigResponse, ButtonCommandTriggerConfigResponseOption$Query, ButtonCommandTriggerConfigResponseOption$Set, ButtonCommandTriggerConfigResponseOption$TriggerReport (+1)` |
| `0xED` | `0x1E` | `0x11E` | `StandbyScreensaverAnimationSwitch` | `-` | `ParseErrorResponse, StandbyScreensaverAnimationSwitchResponse, StandbyScreensaverAnimationSwitchResponseOption$Query, StandbyScreensaverAnimationSwitchResponseOption$Set` |
| `0xED` | `0x1F` | `0x11F` | `WakeUpBoot` | `-` | `ParseErrorResponse, WakeUpBootResponse, WakeUpBootResponseOption$Query, WakeUpBootResponseOption$Set` |
| `0xED` | `0x20` | `0x120` | `WearingCalibration` | `-` | `ParseErrorResponse, WearingCalibrationResponse, WearingCalibrationResponseOption$Calibrate, WearingCalibrationResponseOption$QueryMethod` |
| `0xED` | `0x21` | `0x121` | `VirtualSound` | `-` | `ParseErrorResponse` |
| `0xED` | `0x22` | `0x122` | `WifiSpeakerSong` | `-` | `-` |
| `0xED` | `0x23` | `0x123` | `AppConnectionRecordClear` | `-` | `AppConnectionRecordClearResponse, ParseErrorResponse` |
| `0xED` | `0x24` | `0x124` | `AesAuthentication` | `-` | `AesAuthenticationResponse, ParseErrorResponse` |

### 3.3 旧模块 (`product_connect.command.CommandIndex`) 独有补充指令（29 组）

> 新版 `lib_edifier_device` 未收录的早期/助听/OTA 指令（`0xEC` 域）：

| Wire | 名称 |
|---|---|
| `0x10` | `ota_ready` |
| `0x11` | `ota_start_master / dolby_query` |
| `0x12` | `ota_start_sub / dolby_set` |
| `0x14` | `sub_out_set` |
| `0x20` | `assist_eq_query` |
| `0x21` | `assist_eq_set` |
| `0x22` | `assist_eq_save` |
| `0x23` | `assist_eq_name_query` |
| `0x24` | `assist_eq_hearing_test_start` |
| `0x25` | `assist_eq_hearing_test_end` |
| `0x28` | `assist_anti_howling_state_query` |
| `0x29` | `assist_anti_howling_enable` |
| `0x30` | `assist_anti_howling_disable` |
| `0x31` | `seven_sensing_translucent_query` |
| `0x32` | `seven_sensing_translucent_set` |
| `0x33` | `seven_sensing_model_query` |
| `0x34` | `seven_sensing_model_set` |
| `0x35` | `seven_sensing_wdrc_query` |
| `0x36` | `seven_sensing_wdrc_set` |
| `0x39` | `seven_sensing_anc_state_query` |
| `0x40` | `seven_sensing_anc_state_set` |
| `0x41` | `seven_sensing_nr_query` |
| `0x42` | `seven_sensing_nr_set` |
| `0x5E` | `wind_noise_and_air_leakage_handle` |
| `0xB7` | `sound_adaptive_query` |
| `0xDB` | `voice_chip_gain_query` |
| `0xDC` | `voice_chip_gain_set` |
| `0xE5` | `ota_3 / tips_eq_query` |
| `0xE6` | `tips_eq_set` |

### 3.4 充电仓独立协议指令 (`BoxCommandIndex`，共 34 条)

| 指令码 | 名称 |
|---|---|
| `1` (`0x01`) | `box_function_query` |
| `2` (`0x02`) | `box_version` |
| `3` (`0x03`) | `box_reset` |
| `4` (`0x04`) | `box_bat_query` |
| `5` (`0x05`) | `box_screen_query` |
| `6` (`0x06`) | `box_screen_set` |
| `7` (`0x07`) | `box_wallpaper_set` |
| `8` (`0x08`) | `box_time_calibration_set` |
| `9` (`0x09`) | `box_turntable_query` |
| `10` (`0x0A`) | `box_turntable_set` |
| `11` (`0x0B`) | `box_turntable_style_set` |
| `12` (`0x0C`) | `box_decompressor_query` |
| `13` (`0x0D`) | `box_decompressor_set` |
| `14` (`0x0E`) | `box_decompressor_style_set` |
| `15` (`0x0F`) | `box_barrage_query` |
| `16` (`0x10`) | `box_barrage_set` |
| `17` (`0x11`) | `box_disconnect` |
| `18` (`0x12`) | `box_power_on_tone_query` |
| `19` (`0x13`) | `box_power_on_tone_set` |
| `20` (`0x14`) | `box_firmware_upgrade` |
| `21` (`0x15`) | `box_screen_page_state_query` |
| `22` (`0x16`) | `box_screen_page_state_set` |
| `23` (`0x17`) | `box_audio_record_state_query` |
| `24` (`0x18`) | `box_audio_record_set` |
| `25` (`0x19`) | `box_file_list_query` |
| `26` (`0x1A`) | `box_file_download` |
| `27` (`0x1B`) | `box_ai_conversation` |
| `28` (`0x1C`) | `box_find_phone` |
| `29` (`0x1D`) | `earphone_ai_intercom_state` |
| `30` (`0x1E`) | `wallpaper_tone_set` |
| `31` (`0x1F`) | `box_screen_pet_query` |
| `32` (`0x20`) | `box_screen_pet_set` |
| `33` (`0x21`) | `box_exception_code` |
| `37` (`0x25`) | `find_box` |

---

## 4. 设备功能判定体系全解

### 4.1 `0xEC 0xD8` (`DeviceFunctionQueryResponse`) 完整 32 字节位图 (`p[0]..p[31]`)

> 耳机连接后第一时间发送 `AA EC D8 00 00 <sum8>` 查询能力位图。以下所有偏移均由 Dalvik 字节码逐指令提取验证（含长度守卫 `payload.length >= N`）。

| 字节 | 最小长度 | 字段名 | 类型 | 精确解析规则 |
|---|---|---|---|---|
| `p[0]` | `>=1` | `isTws` | `Z` | `(p[0] >> 7) & 1 == 1` |
| `p[0]` | `>=1` | `isPeer` | `Z` | `(p[0] >> 6) & 1 == 1` |
| `p[0]` | `>=1` | `isRChannel` | `Z` | `(p[0] >> 5) & 1 == 1` |
| `p[0]` | `>=1` | `ncGroupIndex` | `I` | `p[0] & 0x0F` (决定 `ProtocolConfigurations.getANC(idx)`) |
| `p[0]` | `>=1` | `isSupportNc` | `Z` | `ncGroupIndex > 0` |
| `p[1]` | `>=2` | `batteryLevel` | `I` | `(p[1]) & 0xFF` |
| `p[1]` | `>=2` | `batteryDisplayType` | `BatteryDisplayType` | `BatteryDisplayType$Companion.fromValue(p[1])` |
| `p[1]` | `>=2` | `isSupportShowBattery` | `Z` | `BatteryDisplayType$Companion.fromValue(p[1]) == 1` |
| `p[2]` | `>=3` | `isSupportGetBluetoothName` | `Z` | `p[2] bit 0` |
| `p[3]` | `>=4` | `bluetoothRenameType` | `BluetoothRenameType` | `BluetoothRenameType$Companion.fromValue((p[3]) & 0xFF)` |
| `p[4]` | `>=5` | `isSupportGetBluetoothMac` | `Z` | `p[4] bit 0 == 1` |
| `p[4]` | `>=5` | `isSupportGetCMEI` | `Z` | `p[4] bit 1 == 1` |
| `p[5]` | `>=6` | `isSupportGetDeviceVersion` | `Z` | `p[5] bit 0` |
| `p[6]` | `>=7` | `isSupportDisconnectA2dp` | `Z` | `p[6] bit 0` |
| `p[7]` | `>=8` | `isSupportRepair` | `Z` | `p[7] bit 0` |
| `p[8]` | `>=9` | `isSupportAutoShutdownWithoutAudioInput` | `Z` | `p[8] bit 0` |
| `p[9]` | `>=10` | `timerShutdownGroupIndex` | `I` | `(p[9]) & 0xFF` |
| `p[9]` | `>=10` | `isSupportTimerShutdown` | `Z` | `0 < ((p[9]) & 0xFF)` |
| `p[10]` | `>=11` | `isSupportShutdown` | `Z` | `p[10] bit 0` |
| `p[11]` | `>=12` | `isSupportShowManual` | `Z` | `p[11] bit 0` |
| `p[12]` | `>=13` | `isSupportAndroidSppOta` | `Z` | `(p[12]) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportAndroidBleOta` | `Z` | `((p[12]) >> 1) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportIosMfiOta` | `Z` | `((p[12]) >> 2) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportIosBleOta` | `Z` | `((p[12]) >> 3) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportShareMe` | `Z` | `((p[12]) >> 4) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportTapReset` | `Z` | `((p[12]) >> 5) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportStepCount` | `Z` | `((p[12]) >> 6) & 0x01 == 1` |
| `p[12]` | `>=13` | `isSupportVoiceCtrlSwitch` | `Z` | `((p[12]) >> 7) & 0x01 == 1` |
| `p[13]` | `>=14` | `eqGroupIndex` | `I` | `(p[13]) & 0xFF` |
| `p[14]` | `>=15` | `skin` | `I` | `(p[14]) & 0xFF` |
| `p[15]` | `>=16` | `isSupportOnShake` | `Z` | `(p[15]) & 0x01 == 1` |
| `p[15]` | `>=16` | `isSupportOffShake` | `Z` | `((p[15]) >> 1) & 0x01 == 1` |
| `p[15]` | `>=16` | `isSupportCallShake` | `Z` | `((p[15]) >> 2) & 0x01 == 1` |
| `p[15]` | `>=16` | `isSupportWxShake` | `Z` | `((p[15]) >> 3) & 0x01 == 1` |
| `p[15]` | `>=16` | `isSupportShake` | `Z` | `((p[15]) >> 7) & 0x01 == 1` |
| `p[16]` | `>=17` | `tap` | `I` | `(p[16]) & 0xFF` |
| `p[17]` | `>=18` | `isSupportLedSettings` | `Z` | `(p[17]) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportBeepSwitchSettings` | `Z` | `((p[17]) >> 1) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportInEarDetectionSettings` | `Z` | `((p[17]) >> 2) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportTapSensitiveSettings` | `Z` | `((p[17]) >> 3) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportBeepVolumeSettings` | `Z` | `((p[17]) >> 4) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportDeviceResetSettings` | `Z` | `((p[17]) >> 5) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportScene` | `Z` | `((p[17]) >> 6) & 0x01 == 1` |
| `p[17]` | `>=18` | `isSupportShowBoxBattery` | `Z` | `((p[17]) >> 7) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportWearingFitDetection` | `Z` | `(p[18]) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportLHDC` | `Z` | `((p[18]) >> 1) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportLDAC` | `Z` | `((p[18]) >> 2) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportEarmuffsSwitch` | `Z` | `((p[18]) >> 3) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportAntiWindNoiseSettings` | `Z` | `((p[18]) >> 4) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportDeviceAirLeakDetection` | `Z` | `((p[18]) >> 5) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportClearPairingRecord` | `Z` | `((p[18]) >> 6) & 0x01 == 1` |
| `p[18]` | `>=19` | `isSupportLightColorSettings` | `Z` | `((p[18]) >> 7) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportInputSourceSettings` | `Z` | `(p[19]) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportVolumeSettings` | `Z` | `((p[19]) >> 1) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportSnapdragonSound` | `Z` | `((p[19]) >> 2) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportAmbientLightTimerOffSettings` | `Z` | `((p[19]) >> 3) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportMusicInfoCtrl` | `Z` | `0 == (((p[19]) >> 4) & 0x01)` |
| `p[19]` | `>=20` | `isSupportPressSensation` | `Z` | `((p[19]) >> 5) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportTouchSensation` | `Z` | `((p[19]) >> 6) & 0x01 == 1` |
| `p[19]` | `>=20` | `isSupportAmbientLight` | `Z` | `((p[19]) >> 7) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportSoundSpace` | `Z` | `(p[20]) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportBeepBuiltinSettings` | `Z` | `((p[20]) >> 1) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportHiResWireless` | `Z` | `((p[20]) >> 2) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportTapSensation` | `Z` | `((p[20]) >> 3) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportHearingProtection` | `Z` | `((p[20]) >> 4) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportTimeSyncTimestamp` | `Z` | `((p[20]) >> 5) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportRecovery` | `Z` | `((p[20]) >> 6) & 0x01 == 1` |
| `p[20]` | `>=21` | `isSupportMultiConnection` | `Z` | `((p[20]) >> 7) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportTimeCalibration` | `Z` | `(p[21]) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportFastCharge` | `Z` | `((p[21]) >> 1) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportDenoiseMode` | `Z` | `((p[21]) >> 2) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportStudy` | `Z` | `((p[21]) >> 3) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportSmartLight` | `Z` | `((p[21]) >> 4) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportMultiBeep` | `Z` | `((p[21]) >> 5) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportDataUpload` | `Z` | `((p[21]) >> 6) & 0x01 == 1` |
| `p[21]` | `>=22` | `isSupportLightSettings` | `Z` | `((p[21]) >> 7) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportHdAudioCodec` | `Z` | `(p[22]) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportPickupAudioLight` | `Z` | `((p[22]) >> 1) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportEarphoneRecord` | `Z` | `((p[22]) >> 2) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportQqSq` | `Z` | `((p[22]) >> 3) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportBesDfuUpgrade` | `Z` | `((p[22]) >> 4) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportHealthyTip` | `Z` | `((p[22]) >> 5) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportBluetoothPairRecord` | `Z` | `((p[22]) >> 6) & 0x01 == 1` |
| `p[22]` | `>=23` | `isSupportLHDC192` | `Z` | `((p[22]) >> 7) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportSavingPowerMode` | `Z` | `(p[23]) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportMic` | `Z` | `((p[23]) >> 1) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportTwsPairing` | `Z` | `((p[23]) >> 2) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportHeartRateDetection` | `Z` | `((p[23]) >> 3) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportHiResWired` | `Z` | `((p[23]) >> 4) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportWearingSealDetection` | `Z` | `((p[23]) >> 5) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportBeepLanguage` | `Z` | `((p[23]) >> 6) & 0x01 == 1` |
| `p[23]` | `>=24` | `isSupportSoundTrackSetting` | `Z` | `((p[23]) >> 7) & 0x01 == 1` |
| `p[24]` | `>=25` | `beepLanguage` | `FirmwarePromptToneLanguageType` | `FirmwarePromptToneLanguageType$Companion.fromValue((p[24]) & 0xFF)` |
| `p[25]` | `>=26` | `isSupportDongle` | `Z` | `(p[25]) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportBassSettings` | `Z` | `((p[25]) >> 1) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportEarphoneInoutDetection` | `Z` | `((p[25]) >> 2) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportBloodOxygenDetection` | `Z` | `((p[25]) >> 3) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportEqTips` | `Z` | `((p[25]) >> 4) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportTextTransport` | `Z` | `((p[25]) >> 5) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportSmartNoTakeOff` | `Z` | `((p[25]) >> 6) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportScreenSettings` | `Z` | `((p[25]) >> 7) & 0x01 == 1` |
| `p[25]` | `>=26` | `isSupportDeviceCustomFile` | `Z` | `((p[25]) >> 7) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportHwaRes` | `Z` | `(p[26]) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportAiChatByPhoneRecord` | `Z` | `((p[26]) >> 1) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportBoxBle` | `Z` | `((p[26]) >> 2) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportTimeSyncYearMonthDayHourMinSec` | `Z` | `((p[26]) >> 3) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportAiChatByEarphoneRecord` | `Z` | `((p[26]) >> 4) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportPowerOnVolumeMemory` | `Z` | `((p[26]) >> 5) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportTfSetting` | `Z` | `((p[26]) >> 6) & 0x01 == 1` |
| `p[26]` | `>=27` | `isSupportPickupAudioMicSettings` | `Z` | `((p[26]) >> 7) & 0x01 == 1` |
| `p[27]` | `>=28` | `isSupportPowerOnOffSync` | `Z` | `p[27] bit 0 == 1` |
| `p[27]` | `>=28` | `isSupportBodySensingCtrl` | `Z` | `p[27] bit 1` |
| `p[27]` | `>=28` | `isSupportWifiPairNet` | `Z` | `p[27] bit 2` |
| `p[27]` | `>=28` | `isSupportScreenCustomUpload` | `Z` | `p[27] bit 3` |
| `p[27]` | `>=28` | `isSupportHdAudioCodecIos` | `Z` | `p[27] bit 4` |
| `p[27]` | `>=28` | `isSupportAiCoachAuth` | `Z` | `p[27] bit 5` |
| `p[27]` | `>=28` | `isSupportHeartRateWarning` | `Z` | `p[27] bit 6` |
| `p[27]` | `>=28` | `isSupportEqCompensationDetection` | `Z` | `p[27] bit 7` |
| `p[28]` | `>=29` | `isSupportDevHeartbeat` | `Z` | `(p[28]) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportBluetoothPairBlacklist` | `Z` | `((p[28]) >> 1) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportInEarMonitor` | `Z` | `((p[28]) >> 2) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportEarphoneScreenSettings` | `Z` | `((p[28]) >> 3) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportBassOutput` | `Z` | `((p[28]) >> 4) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportMicSensitiveSettings` | `Z` | `((p[28]) >> 5) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportPowerSavingSettings` | `Z` | `((p[28]) >> 6) & 0x01 == 1` |
| `p[28]` | `>=29` | `isSupportMeetingRecordNc` | `Z` | `((p[28]) >> 7) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportHotNews` | `Z` | `(p[29]) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportOta3MultiSendSingleReceive` | `Z` | `((p[29]) >> 1) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportAiSettingQuery` | `Z` | `((p[29]) >> 2) & 0x01 == 1` |
| `p[29]` | `>=30` | `isHideTranslationDoubleTapPopup` | `Z` | `((p[29]) >> 3) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportVitalSigns` | `Z` | `((p[29]) >> 4) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportDolbyAudio` | `Z` | `((p[29]) >> 5) & 0x01 == 1` |
| `p[29]` | `>=30` | `isDeviceStateQueryByCmdF2` | `Z` | `((p[29]) >> 6) & 0x01 == 1` |
| `p[29]` | `>=30` | `isSupportLoudness` | `Z` | `((p[29]) >> 7) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportDeviceAuthorization` | `Z` | `(p[30]) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportLearningFunction` | `Z` | `((p[30]) >> 1) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportGestureLearning` | `Z` | `((p[30]) >> 2) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportButtonCommandTriggerConfig` | `Z` | `((p[30]) >> 3) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportStandbyScreensaverAnimationSwitch` | `Z` | `((p[30]) >> 4) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportWakeUpBoot` | `Z` | `((p[30]) >> 5) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSupportWearingCalibration` | `Z` | `((p[30]) >> 6) & 0x01 == 1` |
| `p[30]` | `>=31` | `isSceneDolbyFlagRequired` | `Z` | `((p[30]) >> 7) & 0x01 == 1` |
| `p[31]` | `>=32` | `isSupportMicSoundEffect` | `Z` | `(p[31]) & 0x01 == 1` |
| `p[31]` | `>=32` | `isSupportWifiSpeakerSong` | `Z` | `((p[31]) >> 1) & 0x01 == 1` |
| `p[31]` | `>=32` | `isSupportVirtualSound` | `Z` | `((p[31]) >> 2) & 0x01 == 1` |
| `p[31]` | `>=32` | `isOtaBootModeRequired` | `Z` | `((p[31]) >> 3) & 0x01 == 1` |

> [!IMPORTANT]
> **字节码核实细节**：`p[25]` 的 `bit 7` 同时写入 `isSupportScreenSettings` 和 `isSupportDeviceCustomFile`（偏移 `0x047c` 与 `0x047e`）；`p[19]` 的 `bit 4` (`isSupportMusicInfoCtrl`) 使用反向判断 `if-eq`（**位为 0 表示支持**），移植时务必留意！

**关键枚举取值**：
- `BatteryDisplayType` (`p[1]`): `0=Unsupported`, `1=ExactLevel`, `2=LevelHidden`, `-1=Unknown`
- `BluetoothRenameType` (`p[3]`): `Unsupported`, `Bytes24NoReboot`, `Bytes24Package`, `Bytes29Package`, `Bytes30`, `Bytes30Package`, `Bytes35`, `Unknown`
- `FirmwarePromptToneLanguageType` (`p[24]`): `0=None`, `1=Chinese`(注：完整顺序见 JSON/DEX), `2=English`, `3=Japanese`, `4=Korean`, `-1=Unknown`

### 4.2 内置分组配置字典 (`ProtocolConfigurations` 66 方法 + `lib_base.protocol` 44 个分组类)

**`lib_base.protocol` 静态分组表**：
- **`HDCodecGroup`**：`HDCodec01` .. `HDCodec12`（共 18 个索引与 `ProtocolConfigurations.getHighDefinitionAudioCodec` 对应），引用 `HDCodecData`（`LdacStyle01`, `LhdcStyle01..04`）。
- **`BeepGroup`**：11 组（`P01`, `P02`, `P03`, `P04`, `P05`, `P06`, `P07`, `P0D`, `P0F`, `P12`, `P16`），支持 `Progress` / `Selector` / `Switcher` 三种控件类型。
- **`SmartNoTakeOffGroup`**：5 组（`Group01` .. `Group05`），对应 `SmartFeature` 灵敏度/恢复时间/开关。
- **`EQGroup`**：`EQ_35`（经典预设基类，新版 `ProtocolConfigurations.getEQ` 已扩充至 **98 组**）。
- **`BoxScreenConfig`**：`B00`, `B01`（智能仓屏幕字段映射）。
- **`DolbySecondary`**：`Dolby01`；`EQCompensationCalibrate`：`Index_00`。

**`ProtocolConfigurations` 全量方法索引（66 个）**：

| 方法 | 分组规模 | 字节码指令数 |
|---|---|---:|
| `getANC(I)Ljava/util/List;` | 54 组 (`1..54`) | 1500 |
| `getAiAgentRole(I)Ljava/util/List;` | - | 63 |
| `getAiTalkMode(I)Ljava/util/List;` | - | 19 |
| `getAiWakeupWord(I)Ljava/util/List;` | - | 19 |
| `getAmbientLight(I)Ljava/util/List;` | - | 1500 |
| `getAmbientLightTimers()Ljava/util/List;` | - | 91 |
| `getAudioChannel(I)Ljava/util/List;` | - | 87 |
| `getBassOutputFilter(I)Lcom/edifier/lib_edifier_device/bean/config/BassOutputFilterConfigBean;` | - | 30 |
| `getBassOutputRatio()Ljava/util/List;` | - | 20 |
| `getBuiltInPromptToneFunctions()Ljava/util/List;` | - | 30 |
| `getBuiltInPromptTones()Ljava/util/List;` | - | 65 |
| `getControl(Ljava/lang/Integer;Lkotlin/jvm/functions/Function1;)Lcom/edifier/lib_edifier_device/bean/config/ControlConfigBean;` | - | 1500 |
| `getCustomEqConfig(II)Lcom/edifier/lib_edifier_device/bean/config/CustomEqConfigBean;` | 21 组 (`1..21`) | 633 |
| `getCustomizeTheme(I)Ljava/util/List;` | - | 33 |
| `getDolbyAudioOptionEffect()Ljava/util/List;` | - | 25 |
| `getDolbyAudioOptionEffect(I)Ljava/util/List;` | - | 32 |
| `getEQ(I)Ljava/util/List;` | 98 组 (`1..98`) | 1500 |
| `getEqCalibrationGame()Ljava/util/List;` | - | 15 |
| `getFmSearchDirection()Ljava/util/List;` | - | 20 |
| `getHealthyUsageActivityReminderInterval()Ljava/util/List;` | - | 25 |
| `getHealthyUsageDurationReminder()Ljava/util/List;` | - | 30 |
| `getHighDefinitionAudioCodec(I)Lcom/edifier/lib_edifier_device/bean/config/HDStateConfigBean;` | 18 组 (`1..18`) | 116 |
| `getHotNewsMode()Ljava/util/List;` | - | 25 |
| `getInEarDetectionOptions(I)Ljava/util/List;` | - | 67 |
| `getInputSource(I)Ljava/util/List;` | 32 组 (`1..32`) | 1469 |
| `getLearningMonitorDuration()Ljava/util/List;` | - | 41 |
| `getLearningRecordingStyle()Ljava/util/List;` | - | 15 |
| `getLearningScene()Ljava/util/List;` | - | 20 |
| `getMicDJEffect(I)Ljava/util/List;` | - | 64 |
| `getMicSoundEffect(I)Ljava/util/List;` | - | 114 |
| `getMusicOption(I)Ljava/util/List;` | - | 46 |
| `getMusicTheme(I)Ljava/util/List;` | - | 20 |
| `getPersonalityTheme(I)Ljava/util/List;` | - | 81 |
| `getPixelCarouselSpeed(I)Ljava/util/List;` | - | 23 |
| `getPixelContentType(I)Ljava/util/List;` | - | 28 |
| `getPixelCountdownMode(I)Ljava/util/List;` | - | 18 |
| `getPixelCountdownState(I)Ljava/util/List;` | - | 43 |
| `getPixelLyricsAnimation(I)Ljava/util/List;` | - | 33 |
| `getPixelOperationType(I)Ljava/util/List;` | - | 43 |
| `getPixelPersonalityTheme(I)Ljava/util/List;` | - | 53 |
| `getPixelTextAlignment(I)Ljava/util/List;` | - | 28 |
| `getPixelTextDirection(I)Ljava/util/List;` | - | 18 |
| `getPixelTextDisplayMode(I)Ljava/util/List;` | - | 18 |
| `getPixelTimeToolType(I)Ljava/util/List;` | - | 23 |
| `getPixelTimerMode(I)Ljava/util/List;` | - | 18 |
| `getPixelTimerState(I)Ljava/util/List;` | - | 38 |
| `getProductLightColors()Ljava/util/List;` | - | 125 |
| `getPromptToneLanguage(I)Ljava/util/List;` | - | 18 |
| `getScene(I)Ljava/util/List;` | 23 组 (`0..22`) | 884 |
| `getScreenImageCarouselOrder(I)Ljava/util/List;` | - | 18 |
| `getScreenImageCarouselSpeed(I)Ljava/util/List;` | - | 25 |
| `getScreenTimeOption(I)Ljava/util/List;` | - | 38 |
| `getSmartWearRecoveryTime(I)Ljava/util/List;` | - | 51 |
| `getSmartWearSensitivity(I)Ljava/util/List;` | - | 25 |
| `getSportAction()Ljava/util/List;` | - | 25 |
| `getTapSensitivityOptionData()Ljava/util/List;` | - | 20 |
| `getTextActionEffect(I)Ljava/util/List;` | - | 18 |
| `getTextAlignEffect(I)Ljava/util/List;` | - | 45 |
| `getTextScrollEffect(I)Ljava/util/List;` | - | 19 |
| `getTextScrollSpeed(I)Ljava/util/List;` | - | 24 |
| `getVoiceControlDoubleOption(I)Ljava/util/List;` | - | 55 |
| `getWakeupRespond(I)Ljava/util/List;` | - | 23 |
| `getWallpaperOption(I)Ljava/util/List;` | - | 35 |
| `getWearingCalibrationStatus(I)Ljava/util/List;` | - | 65 |
| `getWifiSpeakerSongListTypes()Ljava/util/List;` | - | 11 |
| `getWifiSpeakerSongPlayModes()Ljava/util/List;` | - | 25 |

### 4.3 高清音频编码 (`0x91/0x92`)、双设备连接 (`0x7C/0x7D`) 与设备异常 (`0x16`) 精确线协议

#### 4.3.1 高清音频编码 (`0xEC 0x91` 查询 / `0xEC 0x92` 设置，`HighDefinitionAudioCodecCodec`)
- **线格式随分组类型动态变化**（务必按 `groupIndex = payload[0]` 查表决定长度）：
  - **纯 LDAC 组**（`G4, G8, G9, G12, G14, G15, G16, G17`）：**2 字节** `[groupIndex, ldacMode]`
  - **纯 LHDC 组**（`G7, G10, G13, G18`）：**2 字节** `[groupIndex, lhdcMode]`
  - **双编码组 `LdacAndLhdc`**（`G1, G2, G3, G5, G6, G11`）：**必须为 3 字节** `[groupIndex, ldacMode, lhdcMode]`（开启其中一种编码时，另一槽位必须置 `0x00`；发 2 字节会导致 `lhdcMode` 错位落入 `ldacMode` 槽位）
- **LDAC 档位值 (`LdacStyle01`)**：`0 = 关闭 LDAC`，`1 = 44.1 / 48 kHz`，`2 = 96 kHz`
- **LHDC 档位值**：`0 = 关闭 LHDC`，`1 = 48 kHz`（或 `44.1/48 kHz` / `48 kHz / 400 kbps`），`2 = 96 kHz`（或 `96 kHz / 500 kbps`），`3 = 192 kHz`（或 `192 kHz / 900 kbps`，`G11` 仅 0..2 三档）
- **18 组硬件生效行为 (`HDDescription`)**：

| 组号 (`groupIndex`) | 支持编码 | 硬件生效行为 (`HDDescription`) | 说明 |
|---|---|---|---|
| `G1` | LDAC + LHDC (`48k/96k/192k`) | `ProductRepair` | 生效后断连并**进入蓝牙配对状态** |
| `G2` | LDAC + LHDC (`44.1·48k/96k/192k`) | `ProductReconnect` | 生效后短暂重连 |
| `G3` | LDAC + LHDC (`400k/500k/900kbps`) | `ProductReconnect` | 生效后短暂重连 |
| `G4, G9, G12, G14..G17` | 仅 LDAC | `ProductReconnect` | 生效后短暂重连（如 `Fit900NB Turbo` 为 `G17`） |
| **`G5, G6`** | LDAC + LHDC (`48k/96k/192k`) | **`ProductRepairAndCloseMultiConnection`** | 生效后**进入蓝牙配对状态，并暂时关闭双设备连接**（如 `W820NB臻品版` 为 `G5`） |
| **`G7`** | 仅 LHDC (`48k/96k/192k`) | **`ProductRepairAndCloseMultiConnection`** | 生效后进入蓝牙配对状态，并暂时关闭双设备连接 |
| **`G8`** | 仅 LDAC | **`ProductRepairAndCloseMultiConnection`** | 生效后进入蓝牙配对状态，并暂时关闭双设备连接 |
| `G10` | 仅 LHDC (`48k/96k/192k`) | `ProductReconnect` | 生效后短暂重连 |
| **`G11`** | LDAC + LHDC (`44.1·48k/96k`) | **`ProductRepair`** | 生效后进入蓝牙配对状态 |
| `G13, G18` | 仅 LHDC (`44.1·48k/96k/192k`) | `ProductReconnect` | 生效后短暂重连 |

#### 4.3.2 双设备连接 (`0xEC 0x7C` 查询 / `0xEC 0x7D` 设置，`MultipointConnectionStateOption`)
- **Legacy 1 字节格式**：`[state]`，`1 = 关闭`，`2 = 开启`（默认需重启蓝牙且与高清编码互斥）。
- **Indexed 2 字节格式**：`[index, state]`，`state` 为 `0 = 关闭`，`1 = 开启`；设置时须回传同一 `index`：

| `index` | `isRestartBluetoothRequired`（切换后需重启进配对） | `isMutuallyExclusiveWithHighDefinitionAudio`（与 LDAC/LHDC 互斥） |
|---:|:---:|:---:|
| `0` | **是** | **是** |
| `1` | 否（仅重连） | **是** |
| `2` | **是** | 否（可共存，高码率可能卡顿） |
| `3` | 否（仅重连） | 否（可共存） |

#### 4.3.3 设备异常上报 (`0xEC 0x16`，`DeviceExceptionReport`)
- 常见单字节错误码（`payload[0]`）：
  - `0x01`：仅在双耳均在线情况下可用
  - `0x02`：请将一只耳机放入充电盒
  - `0x03`：连接状态下无法开启该功能
  - `0x04`：**双设备连接开启时无法开启高清音频编码**（互斥拦截）
  - `0x07`：空间音频模式下不支持调整 EQ
  - `0x08`：**当前功能与高清音频编码互斥，需先关闭 LDAC / LHDC 后重试**（关闭后设备重启/重连）

---

## 5. EC v8.5.8 全量 359 款设备分类与能力矩阵

### 5.1 协议 × 加密交叉分布
- `protocol-version=2, encryption-method=0`：**156 款**（主流明文 V2）
- `protocol-version=2, encryption-method=16 (0x10)`：**87 款**（主流 `0xA5` XOR V2）
- `protocol-version=1, encryption-method=0`：**23 款**（早期 V1，CRC16 初始值 `0x2019`）
- `protocol-version=NONE, encryption-method=NONE`：**93 款**（按 `HeadsetType`：`1:47, 2:18, 3:16, 4:9, 6:3`；含 50 款带 SPP UUID、43 款不带 SPP UUID；68 款 `is_show=1`、25 款隐藏旧款。主要包含早期高通未写 `<connection-config>` 的型号如 W800BT/TWS NB/NB2，以及部分新入库未填完 Note 字段的机型如 W830 Evo / W860 Evo / W900NB 变体）

### 5.2 6 大 `HeadsetType` 形态分布

| `HeadsetType` | 推定形态 | 数量 | `pv` 分布 | `em` 分布 | 主流芯片方案 (`ProductScheme`) | 代表机型 |
|---:|---|---:|---|---|---|---|
| `1` | **TWS 真无线入耳/半入耳/开放式** | `196` | V2:134, NONE:47, V1:15 | 0:88, 16:61, NONE:47 | BES(61), JL/杰理(38), 高通(11) | Lolli 3, Lolli3 ANC, NeoBuds Pro, TWS5 Pro |
| `2` | **头戴式无线耳机 (Over-Ear)** | `62` | V2:41, NONE:18, V1:3 | 0:27, 16:17, NONE:18 | BES(18), 杰理/JL(10+), 高通(11) | W820NB, W830NB, W900NB, Fit900NB Turbo, STAX SPIRIT S3/S5 |
| `3` | **颈挂式耳机 (Neckband)** | `30` | V2:9, NONE:16, V1:5 | 0:7, 16:7, NONE:16 | Qualcomm/高通(17), BES(7), 中科蓝汛(2) | W200BT Plus, W280NB, W380NB |
| `4` | **音箱/桌面音频 (Speaker)** | `64` | V2:55, NONE:9 | 0:54, 16:1, NONE:9 | BES(13), 杰理/JL(15), 炬芯(2) | S3000MKII, QD35, M25, NEW-X |
| `6` | **有线 / USB-C 耳机** | `6` | V2:3, NONE:3 | 0:2, 16:1, NONE:3 | BES(2) | H180 Plus (Type-C), P180 USB-C, H1000 光年 |
| `11` | **独立充电仓配件** | `1` | V2:1 | 0:1 | - | Lolli5 ANC Box |

### 5.3 系列分布 (`Series`, 线上同步 21 个完整命名系列，按 `series_id` 索引)

> `clazz=1` 为耳机类、`clazz=4` 为音箱类。

| `series_id` | 系列名称 | `clazz` | 数量 | 涵盖 `HeadsetType` | 代表型号 |
|---:|---|---:|---:|---|---|
| `1` | 无线系列 Wireless Series | `1` | 110 | `{'2': 29, '1': 59, '3': 21, '4': 1}` | K750W, Zero Buds, TO-U3 Plus, Lolli 3 |
| `2` | 降噪系列 Noise Cancellation Series | `1` | 77 | `{'2': 18, '1': 54, '3': 5}` | MT6, TWS5 Pro, Lolli3 ANC, Lolli Pro 2 |
| `3` | NeoBuds 系列 NeoBuds Series | `1` | 11 | `{'1': 11}` | NeoBuds Pro, NeoBuds Pro, NeoBuds S, NeoBuds S |
| `4` | DreamPods 系列 DreamPods Series | `1` | 3 | `{'1': 3}` | DreamPods 2, DreamPods Pro, DreamPods |
| `5` | 联名系列 Co-Branding Series | `1` | 25 | `{'1': 18, '2': 6, '3': 1}` | Minions的心情, FitPods DSP, FitPods 冇心版, D-Pods |
| `6` | 平板监听系列 STAX SPIRIT Series | `1` | 6 | `{'2': 3, '1': 1, '6': 2}` | STAX SPIRIT S3, STAX SPIRIT S3, STAX SPIRIT S5, STAX SPIRIT S10 |
| `7` | (旧版无命名/未归类) | `-` | 1 | `{'3': 1}` | V3 |
| `10` | S系列 S Series | `4` | 3 | `{'4': 3}` | S3000MKII, S880 MKII, S201MKII |
| `11` | 有线系列 Wired Series | `1` | 6 | `{'6': 6}` | H180 Plus (Type C), P180 USB-C, H230P Type-C, H180 Plus (Type-C) |
| `12` | 花再系列 HaloSolo Series | `1` | 41 | `{'1': 35, '2': 5, '3': 1}` | Zero Buds, TO-U3 Plus, Magic Air, Lambo Pro |
| `13` | 花再系列 Q Series | `4` | 18 | `{'4': 18}` | 光冷能量音箱 NEW-X, QD35, 深渊监听音箱 Halo 2.0, NEW-X PRO |
| `16` | R系列 R Series | `4` | 5 | `{'4': 5}` | R1200BT, R1700BT+, R20, R1000TC II |
| `17` | M系列 M Series | `4` | 16 | `{'4': 16}` | M25, M0, MP85, M330 |
| `18` | 声迈系列 Xemal Series | `1` | 11 | `{'1': 9, '3': 2}` | X3 Air, X200BT, X1, Atombuds AS02 |
| `19` | 开放式系列 Comfo Series | `1` | 24 | `{'1': 23, '3': 1}` | LolliClip, Comfo Run, Comfo Fit, X Fit |
| `20` | e系列 e Series | `4` | 2 | `{'4': 2}` | e25HD, e25HD |
| `21` | B系列 B Series | `4` | 3 | `{'4': 3}` | B2SW, B2, B1 |
| `22` | N系列 N Series | `4` | 4 | `{'4': 4}` | N300, N500, N500 典藏款, N300 |
| `23` | HECATE 电竞系列 HECATE Series | `4` | 5 | `{'4': 5}` | G2500 BAR, G1200, CyberX 聚能音箱, HECATE 光冷小方 |
| `24` | HECATE 电竞系列 HECATE Series | `1` | 16 | `{'1': 6, '2': 9, '3': 1}` | GX07, G2无线版, G5无线版, G30 BT |
| `25` | MR系列 MR Series *(线上新增)* | `4` | 4 | `{'4': 4}` | MR3BT, MR5BT, MR4BT, MR4BT |
| `26` | K系列 K Series *(线上新增)* | `4` | 3 | `{'4': 3}` | K300, K200, K300 |
| `[]` | (旧版无命名/未归类) | `-` | 6 | `{'1': 4, '2': 1, '11': 1}` | FUNBUDS 哆啦A梦, W201BT, Lambo Pro滴滴版, LolliClip AI |

### 5.4 App UI 路由包规模 (`com.edifier.edifierconnect.page.*`)
- `common`: 6806 类（通用业务页面）
- `newskin`: 2089 类（新皮肤标准耳机 UI）
- `flower`: 885 类（花再 Halo/Evo 系列 UI）
- `porch`: 486 类（桌面小组件/发现/弹窗连接）
- `hecate`: 32 类（HECATE 电竞专属）
- `min2`: 21 类、`s3`: 8 类

### 5.5 关键机型 Spot-Check（验证与实际抓包一致）

| 产品 ID | 机型名 | HT | IsTWS | `pv` | `em` | 方案 | 额外 XML | 静态 Flag |
|---|---|---:|---|---|---|---|---|---|
| `#118` | **NeoBuds Pro** | `1` | `True` | `1` | `0` | `BES` | `-` | IsFirmwareUpdate, IsNotify, IsPublish, IsTWS, is_show |
| `#203` | **Lolli Pro 2** | `1` | `True` | `2` | `16` | `BES` | `-` | IsFind, IsNotify, IsPublish, IsTWS, is_show |
| `#351` | **W830NB** | `2` | `False` | `2` | `16` | `BES` | `-` | IsFind, IsNotify, IsPublish, is_show |
| `#610` | **Fit900NB Turbo** | `2` | `False` | `2` | `0` | `-` | `-` | IsFind, IsNotify, IsPublish, IsSupportMeeting, IsSupportQA, IsSupportTranslation, is_show |
| `#624` | **W900NB** | `2` | `False` | `2` | `16` | `-` | `<smart-talk>3</smart-talk>` | IsATT, IsFirmwareUpdate, IsNotify, IsPublish, IsSupportQA, IsSupportTranslation, is_show |

### 5.6 全量 62 款头戴式耳机 (`HeadsetType = 2`) 清单

| ID | 机型名 | `pv` | `em` | 方案 | SPP | Series | 额外静态 Flags |
|---|---|---|---|---|---|---|---|
| `#86` | W800BT 19版 | `NONE` | `NONE` | Qualcomm | N | `[1]` | - |
| `#95` | W800X | `NONE` | `NONE` | Qualcomm | N | `[1]` | - |
| `#99` | W201BT | `NONE` | `NONE` | Qualcomm | N | `[[]]` | - |
| `#100` | W800BT | `NONE` | `NONE` | Qualcomm | N | `[1]` | - |
| `#103` | W800BT Plus | `NONE` | `NONE` | Qualcomm | N | `[1]` | - |
| `#123` | W820NB | `1` | `0` | BES | N | `[1, 2]` | - |
| `#143` | STAX SPIRIT S3 | `2` | `16` | BES | Y | `[1, 6]` | - |
| `#156` | D-Pods | `NONE` | `NONE` | BES | Y | `[2, 5]` | - |
| `#161` | LolliPods Max | `NONE` | `NONE` | BES | Y | `[2]` | - |
| `#167` | STAX SPIRIT S3 | `2` | `16` | 高通 | Y | `[6]` | - |
| `#182` | Free Pro | `NONE` | `NONE` | BES | Y | `[12]` | - |
| `#185` | WH500 | `NONE` | `NONE` | BES | Y | `[1]` | - |
| `#187` | W820NB 双金标版 | `1` | `0` | BES | Y | `[1, 2]` | - |
| `#196` | WH950NB | `NONE` | `NONE` | BES | Y | `[1, 2]` | - |
| `#197` | W860NB Pro | `2` | `16` | BES | Y | `[1, 2]` | IsFind |
| `#218` | W820NB经典版 | `1` | `0` | BES | Y | `[2]` | - |
| `#224` | W820NB Plus | `NONE` | `NONE` | BES | Y | `[1]` | - |
| `#239` | K750W | `2` | `16` | 中科蓝汛 | Y | `[1]` | - |
| `#241` | W800BT Plus | `NONE` | `NONE` | Qualcomm | Y | `[1]` | - |
| `#269` | MT6 | `2` | `16` | BES | Y | `[2]` | - |
| `#270` | STAX SPIRIT S5 | `2` | `16` | 高通 | Y | `[6]` | IsFirmwareUpdate |
| `#272` | WH700NB | `NONE` | `NONE` | BES | Y | `[2]` | - |
| `#285` | W820NB空间音频版 | `2` | `16` | 高通 | Y | `[1]` | IsFind |
| `#287` | LS880NB Pro 龙吟版 | `2` | `16` | BES | Y | `[2]` | - |
| `#306` | LS820NB PRO | `2` | `16` | 高通 | Y | `[5]` | IsFind |
| `#325` | K710W | `2` | `0` | 杰理 | N | `[1]` | IsFind |
| `#348` | W820NB臻品版 | `2` | `16` | 高通 | Y | `[1]` | IsFind |
| `#351` | W830NB | `2` | `16` | BES | Y | `[1]` | IsFind |
| `#352` | W800BT FREE降噪版 | `2` | `0` | 杰理 | Y | `[2]` | - |
| `#354` | Halo Space | `2` | `16` | BES | Y | `[12]` | - |
| `#383` | Fit900NB | `2` | `0` | 杰理 | Y | `[1]` | - |
| `#384` | MT6 Pro | `2` | `0` | 杰理 | Y | `[1]` | - |
| `#386` | W800BT FREE | `2` | `0` | 杰理 | Y | `[1]` | - |
| `#387` | Atom Max | `2` | `0` | 杰理 | Y | `[5]` | - |
| `#388` | Lark Pro | `2` | `0` | 杰理 | Y | `[5]` | - |
| `#394` | FIT CAT | `2` | `0` | JL | Y | `[5]` | - |
| `#402` | W830NB | `NONE` | `NONE` | - | Y | `[5]` | IsFind |
| `#412` | Lark Air | `2` | `0` | 杰理 | Y | `[1]` | - |
| `#422` | K750W Air | `2` | `16` | JL | Y | `[1]` | - |
| `#429` | Evo Space | `2` | `16` | BES | Y | `[12]` | IsFind |
| `#441` | G2无线版 | `2` | `0` | 杰理 | Y | `[24]` | IsFind |
| `#483` | W820NB三金标版 | `2` | `16` | BES | Y | `[2]` | IsFind |
| `#487` | G5无线版 | `2` | `0` | JL | Y | `[24, 1]` | IsFind |
| `#494` | Doo Ace | `2` | `0` | - | Y | `[12]` | IsFind |
| `#520` | G30 BT | `2` | `0` | - | Y | `[24]` | IsFind |
| `#538` | W820NB经典版 | `2` | `16` | - | Y | `[2]` | IsFind |
| `#564` | G3无线版 | `NONE` | `NONE` | - | Y | `[24]` | IsFind, IsVoicePacketSwitching |
| `#565` | W60 | `2` | `0` | - | Y | `[2]` | IsFind |
| `#569` | G5 Max 无线版 | `2` | `0` | - | Y | `[24]` | IsFind |
| `#575` | G3 MAX无线版 | `2` | `0` | - | Y | `[24]` | IsFind |
| `#585` | 花再 Auro Ace | `2` | `0` | - | Y | `[12]` | IsFind, IsSupportScreenSetting |
| `#587` | K750W NC | `2` | `0` | JL | Y | `[1]` | IsSupportQA, IsSupportTranslation |
| `#605` | Atom Max 2.0 | `2` | `0` | - | Y | `[1]` | IsFind, IsSupportQA, IsSupportTranslation |
| `#606` | W800NB | `2` | `0` | - | Y | `[2]` | IsSupportQA, IsSupportTranslation |
| `#610` | Fit900NB Turbo | `2` | `0` | - | Y | `[2]` | IsFind, IsSupportMeeting, IsSupportQA, IsSupportTranslation |
| `#612` | G5 MAX底座版 | `2` | `0` | - | Y | `[24]` | IsFind |
| `#613` | G4 MAX底座版 | `2` | `0` | - | Y | `[24]` | IsFind |
| `#624` | W900NB | `2` | `16` | - | Y | `[1, 2]` | IsATT, IsFirmwareUpdate, IsSupportQA, IsSupportTranslation |
| `#638` | G2 MAX无线版 | `2` | `0` | - | Y | `[24]` | IsFind |
| `#641` | W830 Evo | `NONE` | `NONE` | - | Y | `[1]` | IsFind, IsFirmwareUpdate, IsSupportQA, IsSupportTranslation |
| `#642` | W860 Evo | `NONE` | `NONE` | - | Y | `[1]` | IsFind, IsSupportQA, IsSupportTranslation |
| `#647` | W900NB | `NONE` | `NONE` | - | Y | `[1, 2]` | IsATT, IsFirmwareUpdate, IsSupportQA, IsSupportTranslation |

### 5.7 全量 23 款 Protocol V1 (`protocol-version = 1`) 机型清单

| ID | 机型名 | HT | `em` | 方案 | SPP | Series |
|---|---|---:|---|---|---|---|
| `#101` | Ejoy5 | `1` | `0` | Qualcomm | N | `1` |
| `#110` | Lolli Pods Pro | `1` | `0` | BES | N | `2` |
| `#112` | TWS NB2 Pro | `1` | `0` | BES | N | `2` |
| `#114` | W200BT Plus | `3` | `0` | Qualcomm | N | `1` |
| `#115` | W300BT Plus | `3` | `0` | Qualcomm | N | `1` |
| `#117` | W280NB | `3` | `0` | BES | Y | `1` |
| `#118` | NeoBuds Pro | `1` | `0` | BES | Y | `2` |
| `#119` | TWS NB3 | `1` | `0` | BES | Y | `2` |
| `#120` | FitPods | `1` | `0` | BES | Y | `2` |
| `#123` | W820NB | `2` | `0` | BES | N | `1` |
| `#126` | DreamPods 2 | `1` | `0` | BES | Y | `4` |
| `#129` | DreamPods Pro | `1` | `0` | BES | Y | `2` |
| `#133` | FitPods DSP | `1` | `0` | BES | Y | `2` |
| `#138` | FunBuds 小黄人 | `1` | `0` | BES | N | `2` |
| `#140` | FitPods 冇心版 | `1` | `0` | BES | Y | `2` |
| `#141` | BH10 | `3` | `0` | - | N | `1` |
| `#142` | NeoBuds Pro | `1` | `0` | BES | Y | `2` |
| `#152` | Retro pro | `1` | `0` | BES | Y | `1` |
| `#187` | W820NB 双金标版 | `2` | `0` | BES | Y | `1` |
| `#194` | Air+ | `3` | `0` | 高通 | Y | `12` |
| `#199` | FitPods 冇心版 | `1` | `0` | BES | Y | `1` |
| `#218` | W820NB经典版 | `2` | `0` | BES | Y | `2` |
| `#382` | Lolli Pro 2S | `1` | `0` | BES | Y | `2` |

---

## 6. 面向 `EdifierPods-ColorOS` Fork 的落地架构建议

1. **无需搬运任何云端/DCloud/原生 `.so`**：直接基于 `sonypods-coloros` 的 LibXposed API 102 框架与 ColorOS UI Hook（MyDevices / WirelessSettings / SystemUI / Accessory / Melody），仅替换协议与设备识别层。
2. **协议引擎分三层实现（最小可用集）**：
   - **L1 帧与加密层**：实现 V2 (`AA/BB`, `0xEC/0xED`, `len16`, `sum8`) + `0xA5` XOR（覆盖 243 款现代机型）与 V1 (`CRC16` 初始 `0x2019`，覆盖 23 款老机型）。`AesManager` (`AA ED 24` + 纯 Java `AES/CBC/PKCS5Padding`) 作为可插拔接口预留。
   - **L2 队列与节拍器**：按 `Command` 默认值（`sendDelay=100ms`, `resendInterval=300ms`, `maxResendTimes=3`）设计；对已知对时序敏感机型（如 `Fit900NB Turbo`）支持按型号覆盖初始化间距（如 `150ms`）和写后回读延迟（如 `250ms`）。
   - **L3 能力驱动层**：连接后第一时间发送 `0xEC 0xD8` 获取能力位图，严格按照第 4.1 节位图动态显示 ANC / 通透 / EQ / LDAC / LHDC / 双设备连接 / 低延迟 / 佩戴检测 / 定时关机 / 提示音等功能开关，彻底避免“给不支持该功能的耳机硬塞按钮”。
3. **设备识别与分类**：
   - 用 `catalog/v1/products.json` 裁剪生成的轻量本地字典（仅保留 `id`, `name`, `HeadsetType`, `Series`, `pv`, `em`, `IsTWS`, `SPP`, 关键 Flag）替代 Sony 单品类硬编码，按 `HeadsetType`（`1=TWS`, `2=头戴`, `3=颈挂`, `4=音箱`）路由不同电量/图标/弹窗模板。
   - 与 `sonypods-coloros` 同机共存的隔离方案详见 [Panda35064/edifierpods-coloros](https://github.com/Panda35064/edifierpods-coloros)：限定 `CustomScanStrategy`、增加 A2DP MAC 归属校验、隔离会话状态/假 MAC、强化 `DialogActivity` 设备归属判断。
4. **后续验证点**：
   - 93 款 `pv=NONE` 机型中有部分新款（如 `W830 Evo`、`W860 Evo`、`W900NB` 另一 SKU）可能依赖蓝牙连接后自动探测 V2 明文/XOR，建议实现 `V2 plain` → `V2 XOR 0xA5` → `V1` 的安全探测回退。
   - 对 `isSupportMusicInfoCtrl` (`p[19]` bit 4 反向判定) 及 `p[0]` `ncGroupIndex` 与 `ProtocolConfigurations.getANC(idx)` 的具体档位枚举值，建议下一步按目标测试机型（如 `Fit900NB Turbo` / `W830NB` / `W900NB`）单独导出一份实机抓包对照表。
