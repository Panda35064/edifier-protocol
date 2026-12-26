<div id="top"></div>

<div align="center">

[![Contributors][contributors-shield]][contributors-url]
[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]
[![MITNC-1.1 License][license-shield]][license-url]

<h3>edifier-protocol</h3>

<p>
  非官方漫步者 (EDIFIER) 蓝牙 / USB 协议规范、能力字典与自动化设备配置目录
  <br />
  <a href="docs/protocol-and-device-matrix.md"><strong>协议总览文档 »</strong></a>
  ·
  <a href="catalog/v1/manifest.json">配置索引</a>
  ·
  <a href="https://github.com/Panda35064/edifierpods-coloros">ColorOS 专版客户端</a>
</p>

</div>

> **免责声明**：本仓库为非官方开源研究与互操作性配置仓库，与漫步者 (EDIFIER) 官方无关。仓库不包含任何官方 APK、DEX 或私有密钥；自动化同步工作流所需参数仅存放于 GitHub Actions Secrets。

---

## 目录

- [仓库结构](#仓库结构)
- [客户端热更新接口（`catalog/v1/`）](#客户端热更新接口catalogv1)
- [协议文档与结构字典](#协议文档与结构字典)
- [自动化同步与 CDN 刷新](#自动化同步与-cdn-刷新)
- [本地校验](#本地校验)
- [许可证](#许可证)

---

## 仓库结构

```text
edifier-protocol/
├── .github/workflows/
│   ├── sync-catalog.yml          # 每周一 / 周四定时 + 手动触发：拉取、解密、校验并自动提 PR
│   └── purge-cdn.yml             # PR 合并到 main 后自动刷新 jsDelivr CDN 缓存
├── catalog/
│   └── v1/                       # 多端客户端运行时热更新稳定契约层
│       ├── manifest.json         # <1 KB 轻量版本与 SHA-256 校验索引
│       ├── products.json         # 纯净产品目录（359+ 款，无任何客户端私有字段）
│       ├── series.json           # 21+ 个产品系列目录
│       └── ble_filters.json      # OUI 白名单、泛用 BLE UUID 黑名单与竞品排除前缀
├── schema/                       # 开发期共享结构化字典
│   ├── command_index.json        # 0xEC / 0xED 231 条指令定义
│   ├── d8_capability_schema.json # 0xD8 32 字节能力位图逐位规则
│   ├── protocol_group_tables.json# ANC 54 组 / EQ 98 组 / 场景 23 组映射表
│   ├── feature_texts.json        # 官方功能文案结构化对照
│   └── device_category_matrix.json# 机型分类与协议/加密交叉矩阵
├── docs/
│   ├── protocol-and-device-matrix.md # 完整协议逆向文档与指令总表
│   └── feature-texts.md              # 全量功能文本索引
├── scripts/
│   ├── sync_edifier_catalog.py   # 线上拉取、解密、清洗与 PR 报告生成
│   └── validate_catalog.py       # 护栏校验（数量下限、基准机型、SHA-256、可疑 UUID）
└── LICENSE                       # MIT + No Capture License (MITNC-1.1)
```

---

## 客户端热更新接口（`catalog/v1/`）

推荐客户端对以下 3 组镜像并发竞速，**先拉取 `manifest.json` 比对 SHA-256，有变更再下载对应 JSON**：

| 文件 | 用途 | 主镜像（jsDelivr） |
| --- | --- | --- |
| `manifest.json` | 索引与 SHA-256 校验 | `https://cdn.jsdelivr.net/gh/Panda35064/edifier-protocol@main/catalog/v1/manifest.json` |
| `products.json` | 纯净设备目录 | `https://cdn.jsdelivr.net/gh/Panda35064/edifier-protocol@main/catalog/v1/products.json` |
| `series.json` | 产品系列目录 | `https://cdn.jsdelivr.net/gh/Panda35064/edifier-protocol@main/catalog/v1/series.json` |
| `ble_filters.json` | OUI / 泛用 UUID 过滤规则 | `https://cdn.jsdelivr.net/gh/Panda35064/edifier-protocol@main/catalog/v1/ble_filters.json` |

备用镜像：
- Fastly：`https://fastly.jsdelivr.net/gh/Panda35064/edifier-protocol@main/catalog/v1/<file>`
- GitHub Raw：`https://raw.githubusercontent.com/Panda35064/edifier-protocol/main/catalog/v1/<file>`

---

## 协议文档与结构字典

- [docs/protocol-and-device-matrix.md](docs/protocol-and-device-matrix.md)：传输通道（SPP / BLE / DualBLE / USB HID）、V1/V2 帧格式、明文 / XOR (`0xA5`) / AES 会话握手、231 条 `0xEC / 0xED` 指令表与 `0xD8` 能力位图。
- [docs/feature-texts.md](docs/feature-texts.md)：各功能档位与界面文本对照。
- `schema/` 目录提供可直接被代码消费的 JSON 字典，供 [EDIFIERPods ColorOS](https://github.com/Panda35064/edifierpods-coloros) 与后续通用第三方控制器共用。

---

## 自动化同步与 CDN 刷新

1. **`sync-catalog.yml`**（`cron: '0 2 * * 1,4'` + 手动触发）：
   - 从 GitHub Secrets（`EDIFIER_SIGN_KEY`、`EDIFIER_AES_KEY`、`EDIFIER_AES_IV`）读取同步参数；
   - 拉取并解密线上产品与系列库，剔除客户端私有字段后运行 `validate_catalog.py` 护栏校验；
   - 仅当内容确实变化时自动创建/更新 PR（列出新增/移除/变更机型与可疑泛用 BLE UUID 警告）。
2. **`purge-cdn.yml`**：
   - 当 `main` 分支的 `catalog/v1/**` 更新时自动调用 `purge.jsdelivr.net` 刷新全球缓存。

---

## 本地校验

```sh
python scripts/validate_catalog.py --catalog-dir catalog/v1
```

---

## 许可证

本仓库采用 **MIT + No Capture License (MITNC-1.1)**（`LicenseRef-MITNC-1.1`），详见 [LICENSE](LICENSE)。

> 注意：`MITNC-1.1` 属于 source-available 许可证（非 OSI 认证开源许可证），请在使用、分发与衍生时遵守 `LICENSE` 中的第 1、2 条规定。

[contributors-shield]: https://img.shields.io/github/contributors/Panda35064/edifier-protocol.svg?style=for-the-badge
[contributors-url]: https://github.com/Panda35064/edifier-protocol/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/Panda35064/edifier-protocol.svg?style=for-the-badge
[forks-url]: https://github.com/Panda35064/edifier-protocol/network/members
[stars-shield]: https://img.shields.io/github/stars/Panda35064/edifier-protocol.svg?style=for-the-badge
[stars-url]: https://github.com/Panda35064/edifier-protocol/stargazers
[issues-shield]: https://img.shields.io/github/issues/Panda35064/edifier-protocol.svg?style=for-the-badge
[issues-url]: https://github.com/Panda35064/edifier-protocol/issues
[license-shield]: https://img.shields.io/badge/License-MITNC--1.1-blue.svg?style=for-the-badge
[license-url]: LICENSE
