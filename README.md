# withoutBG Local API for Mac

基于 withoutBG Open Weights、ONNX Runtime、Python 3.12 和 FastAPI 的本地 AI 图片抠图服务，面向 Apple Silicon Mac（M1–M5），尤其是 M5 / 16GB 统一内存设备。可供 Python、Next.js、NiceGUI 等本机应用调用。

> 本项目是 withoutBG Python SDK 的自定义 API 封装（方案一），不是 Swift / Core ML 原生 Mac 应用。默认使用 CPU 推理，无需 API Key；模型及依赖下载完成后可离线运行。尚未在 M5 实机上进行性能和完整推理验证。

## 1. 功能

- 自动识别主体并去除图片背景，输出透明 RGBA PNG。
- 生成灰度 Alpha Mask（白色为前景，黑色为背景，灰色表示部分透明）。
- 生成白底 PNG，适合商品图。
- 本地 HTTP API、Swagger 文档、健康检查及处理耗时响应头。
- aria2 多线程下载、断点续传；模型集中保存在项目目录。
- 单 Worker、单模型对象、串行解码与推理，降低统一内存压力。
- 支持 PM2 后台运行。

## 2. 项目结构

```text
withoutbg/
├── README.md
├── .env.example          # 环境变量模板，提交到 Git
├── .env                  # 实际配置（运行 setup.sh 后生成，不提交）
├── .gitignore
├── .python-version
├── requirements.txt
├── setup.sh              # 创建 uv 环境、安装依赖
├── download_models.sh    # aria2 下载脚本
├── server.py             # FastAPI 服务
├── test.py               # 单张图片本地推理测试
├── .venv/                # uv 虚拟环境（安装后生成）
├── models/withoutbg-openweights/  # 提交许可及配置元数据；ONNX 权重自行下载
├── input/                         # 放置待处理图片，不提交图片
└── output/                        # 生成结果，不提交图片
```

## 3. 环境要求

| 项目 | 建议配置 |
|---|---|
| 操作系统 | macOS，Apple Silicon arm64 |
| 硬件 | Mac M5，16GB 统一内存（目标环境） |
| Python | 3.12 |
| 包管理工具 | uv |
| 下载工具 | aria2 |
| 推理 | ONNX Runtime，默认 CPU |
| 存储 | 模型约 1.5GB，建议预留至少 5GB 磁盘空间供依赖、缓存及输出使用 |
| 服务地址 | http://127.0.0.1:7870 |

先安装 Homebrew（如尚未安装，参见 https://brew.sh/），再安装所需工具：

```bash
brew install uv aria2
uname -m
uv --version
aria2c --version
```

`uname -m` 应输出 `arm64`。若为 `x86_64`，检查是否在 Rosetta 终端中运行。

## 4. 从 GitHub 克隆并部署

以下步骤适用于全新 Apple Silicon Mac。模型权重约 1.5 GB，首次部署需要网络访问 GitHub、PyPI 和 Hugging Face，并建议预留至少 5 GB 空间。项目只发布代码和模型元数据，**不会把约 1.5 GB 的 ONNX 权重放进 GitHub**；请按下方命令下载权重。

先安装 Homebrew（如尚未安装，参见 <https://brew.sh/>），再安装 Git、uv 和 aria2：

```bash
xcode-select --install  # 若 Git 尚不可用；已安装时可跳过
brew install uv aria2
git --version
uv --version
aria2c --version
uname -m                 # Apple Silicon 应输出 arm64
```

克隆项目并安装 Python 3.12 环境及依赖：

```bash
cd ~/Documents
git clone https://github.com/zhangfanxp/withoutbg_api.git
cd withoutbg_api
bash setup.sh
bash download_models.sh
```

`setup.sh` 会安装 Python 3.12、创建 `.venv`、安装 `requirements.txt` 并在 `.env` 不存在时复制 `.env.example`。模型下载脚本把 SDK 所需的 ONNX 文件和配置保存到 `models/withoutbg-openweights/`；可重复运行以续传未完成文件。

把一张待处理图片复制到项目的 `input/test.jpg`（图片不会提交到 GitHub），验证本地推理：

```bash
cp /path/to/your-image.jpg input/test.jpg
.venv/bin/python test.py
open output/test.png
```

启动 API：

```bash
.venv/bin/python server.py
```

访问 Swagger 文档：<http://127.0.0.1:7870/docs>。健康检查：<http://127.0.0.1:7870/health>。如从源码压缩包部署，请先解压，再进入项目根目录运行相同的 `setup.sh` 和 `download_models.sh`。

如果已经安装虚拟环境或下载了模型，可以跳过对应步骤。`setup.sh` 不会覆盖现有 `.env`；下载脚本默认保留已存在且没有 `.aria2` 控制文件的非空文件。

## 5. 手动创建 uv 虚拟环境

如不使用 `setup.sh`，可执行以下命令：

```bash
cd ~/Documents/withoutbg_api
mkdir -p models input output
uv python install 3.12
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
```

检查 Python 和 SDK：

```bash
python --version
python -c "from withoutbg import WithoutBG; print('withoutBG OK')"
python -c "import onnxruntime as ort; print(ort.get_available_providers())"
uv pip show withoutbg
```

即使 ONNX Runtime 列出 `CoreMLExecutionProvider`，也不代表本项目已经使用该后端。当前封装沿用 SDK 默认 CPU 模式；如要原生 Core ML 加速，请另行测试官方 Mac 应用。

依赖安装并非完全锁定版本。部署成功后可以保存实际安装版本：

```bash
uv pip freeze > requirements.lock.txt
```

## 6. 使用 aria2 下载模型

官方模型仓库：<https://huggingface.co/withoutbg/withoutbg-openweights-onnx>

| 文件 | 作用 | 约占磁盘 |
|---|---|---:|
| `withoutbg-open-weights-backbone.onnx` | 特征及路由 | 350 MB |
| `withoutbg-open-weights.onnx` | Matting 分支 | 104 MB |
| `birefnet-general.onnx` | 分割分支 | 1.04 GB |
| `withoutbg-open-weights-stroke-edit.onnx` | 局部编辑图 | 2.51 MB |
| `withoutbg-open-weights.onnx.json` | 模型配置及校验信息 | 约 3 KB |
| `config.json` | 仓库版本元数据 | 不足 1 KB |
| `LICENSE` | 模型许可 | 很小 |
| `THIRD_PARTY_NOTICES.md` | 第三方组件声明 | 很小 |

模型组合约 1.5GB。以上文件应放在同一个目录 `models/withoutbg-openweights/` 内。

```bash
bash download_models.sh
```

下载脚本为每个文件启用最多 16 路连接、断点续传、失败重试；中断后执行相同命令即可继续。Hugging Face 访问较慢时，可以尝试第三方镜像（不保证可用）：

```bash
HF_ENDPOINT=https://hf-mirror.com bash download_models.sh
```

下载脚本使用 `main` 分支作为默认 revision。SDK 自动下载时通常锁定自己的模型版本，因此如需严格复现，先确认 SDK 对应的模型提交 SHA，再设置 `HF_REVISION`。若切换 revision，请先备份或移走旧的整个模型目录，避免新旧文件混用：

```bash
# 将 <commit-sha> 替换为已确认兼容的模型提交 SHA
HF_REVISION='<commit-sha>' bash download_models.sh
```

检查下载情况：

```bash
ls -lh models/withoutbg-openweights/
du -sh models/withoutbg-openweights/
find models/withoutbg-openweights -name '*.aria2'
```

应没有未完成的 `.aria2` 文件。文件存在不等同于校验通过；若 SDK 提示 SHA256 不一致，请移走对应损坏文件及残留控制文件，使用同一 revision 重新下载。脚本不会主动覆盖已有文件。

## 7. 环境变量

创建实际配置文件（如果尚未创建）：

```bash
cp .env.example .env
```

默认配置：

```dotenv
HOST=127.0.0.1
PORT=7870
WITHOUTBG_MODEL_PATH=./models/withoutbg-openweights/withoutbg-open-weights.onnx
HF_HUB_OFFLINE=1
```

| 配置项 | 含义 |
|---|---|
| `HOST` | 默认仅监听本机；不建议将无认证 API 直接暴露到公网 |
| `PORT` | 服务端口；修改后需要重启服务 |
| `WITHOUTBG_MODEL_PATH` | 主 ONNX 文件路径；可用相对项目根目录的路径或绝对路径 |
| `HF_HUB_OFFLINE` | `1` 禁止 Hugging Face Hub 自动联网，手动 aria2 下载不受影响 |

`server.py` 会将模型相对路径解析为绝对路径。Shell 中已经设置的环境变量优先于 `.env`。下载脚本的 `HF_ENDPOINT` 和 `HF_REVISION` 通过命令行环境变量传入，不自动读取 `.env`。

## 8. 本地推理测试

```bash
source .venv/bin/activate
python test.py
```

自定义输入输出：

```bash
python test.py input/product.jpg -o output/product.png
```

使用官方 CLI（CLI 不会自动读取本项目的 `.env`，因此显式设置路径）：

```bash
WITHOUTBG_MODEL_PATH="$PWD/models/withoutbg-openweights/withoutbg-open-weights.onnx" \
HF_HUB_OFFLINE=1 \
.venv/bin/withoutbg input/test.jpg --output output/test.png
```

首次处理可能包含权重加载时间。模型对象初始化完成并不表示所有推理分支都已完成预热。

## 9. 启动 API 服务

```bash
cd ~/Documents/withoutbg_api
lsof -nP -iTCP:7870 -sTCP:LISTEN
.venv/bin/python server.py
```

若端口占用检查没有输出，通常表示没有 TCP 监听进程。若被占用，修改 `.env` 中的 `PORT`，并同步调整后文命令。

- Swagger UI：<http://127.0.0.1:7870/docs>
- OpenAPI JSON：<http://127.0.0.1:7870/openapi.json>
- 健康检查：<http://127.0.0.1:7870/health>

## 10. API 接口

| 请求方法 | 路径 | 功能 | 响应 |
|---|---|---|---|
| GET | `/health` | 模型对象及服务状态 | JSON |
| POST | `/api/remove` | 透明背景图片 | RGBA PNG |
| POST | `/api/mask` | Alpha Mask | 灰度 PNG |
| POST | `/api/white` | 白底图片 | RGB PNG |

三个 POST 接口均使用 `multipart/form-data`，图片字段统一为 `file`。支持 Pillow 能解析的常见图片格式，单文件上限 20 MiB、4000 万像素。模型本身最大推理边长为 4096 像素，超大图片不保证按原尺寸输出。接口没有内置鉴权、批量任务队列或流式进度推送。

### 10.1 健康检查

```bash
curl -sS http://127.0.0.1:7870/health
```

`model_initialized: true` 仅表示模型对象已初始化，仍需通过一次真实图片请求验证推理。

### 10.2 透明背景

```bash
curl --fail-with-body -X POST \
  http://127.0.0.1:7870/api/remove \
  -F 'file=@input/test.jpg' \
  -o output/transparent.png
```

### 10.3 Alpha Mask

```bash
curl --fail-with-body -X POST \
  http://127.0.0.1:7870/api/mask \
  -F 'file=@input/test.jpg' \
  -o output/mask.png
```

### 10.4 白底图片

```bash
curl --fail-with-body -X POST \
  http://127.0.0.1:7870/api/white \
  -F 'file=@input/test.jpg' \
  -o output/white.png
```

成功响应头包括 `X-Process-Time`（秒，包含解码、等待推理锁、推理与 PNG 编码）、`X-Image-Width`、`X-Image-Height`。图片为二进制响应，不是 JSON 或 Base64。失败时可能返回 JSON 错误，需检查 HTTP 状态码，避免将错误内容当成 PNG。

### 10.5 Python 调用示例

```python
from pathlib import Path
import requests

url = 'http://127.0.0.1:7870/api/remove'
source = Path('input/test.jpg')
target = Path('output/transparent.png')

with source.open('rb') as f:
    response = requests.post(url, files={'file': (source.name, f)}, timeout=(10, 300))
    response.raise_for_status()

if response.headers.get('Content-Type', '').split(';')[0] != 'image/png':
    raise RuntimeError('Unexpected response type')
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(response.content)
print('Saved:', target)
print('Processing seconds:', response.headers.get('X-Process-Time'))
```

### 10.6 错误码

| 状态码 | 含义 |
|---|---|
| 400 | 图片为空或无法解码 |
| 413 | 文件大小或像素数超限 |
| 422 | 请求字段缺失或格式错误 |
| 500 | 推理失败，查看服务日志 |
| 503 | 模型未初始化 |

## 11. PM2 后台运行

如果已经安装 PM2，跳过 npm 安装步骤；否则需先安装 Node.js/npm。

```bash
npm install -g pm2
cd ~/Documents/withoutbg_api
pm2 start server.py --name withoutbg --interpreter "$PWD/.venv/bin/python" --cwd "$PWD"
pm2 save
```

常用命令：

```bash
pm2 list
pm2 logs withoutbg
pm2 restart withoutbg
pm2 stop withoutbg
pm2 delete withoutbg
```

若需开机恢复，运行 `pm2 startup` 并按它输出的命令配置 macOS 启动项，再执行 `pm2 save`。仅运行 `pm2 save` 不等于已经设置开机启动。

## 12. 性能测试及内存管理

先用真实图片预热，再重复测试：

```bash
for i in 1 2 3 4 5; do
  curl -sS --fail -F 'file=@input/test.jpg' \
    -o output/benchmark.png -w "request $i: %{time_total}s\n" \
    http://127.0.0.1:7870/api/remove || break
done
```

查看内存压力和服务进程 RSS（KB）：

```bash
memory_pressure
ps -axo pid,rss,%cpu,command | grep '[s]erver.py'
```

建议使用不同主体类型分别测试，因为路由分支不同可能导致耗时差异。Mac 统一内存同时供 CPU/GPU 和系统使用，模型文件大小不等于运行内存。不要为了提高并发盲目增加 Uvicorn Worker；当前代码只允许同一时刻执行一次解码与推理。等待中的请求仍会占用一定资源。如需对外提供服务，建议增加反向代理上传限制、认证和有界队列。

## 13. 常见问题

- **找不到 `.env`**：执行 `cp .env.example .env`；若已经配置则不必覆盖。
- **找不到模型 / 重复下载**：检查 `WITHOUTBG_MODEL_PATH`、同目录配置文件及其他 ONNX 权重；官方 CLI 需显式导出路径。
- **模型校验不一致**：检查 SDK 版本、模型 revision 和残留 `.aria2` 文件，重新下载兼容的完整模型组合。
- **端口冲突**：`lsof -nP -iTCP:7870 -sTCP:LISTEN`；修改端口再重启。
- **首次处理很慢**：可能包含延迟加载，预热后再测速。
- **推理内存压力过高**：停止不必要的服务、缩小输入图片、保持单 Worker；不要将 1.5GB 文件大小当作峰值内存。
- **透明图片显示白底**：检查输出是否为 PNG 且含 Alpha 通道；有些查看器以白色显示透明区域。
- **API 调用错误**：检查上传字段必须为 `file`；查看 `/docs` 和服务日志。

## 14. 更新与版本管理

```bash
source .venv/bin/activate
uv pip install --upgrade -r requirements.txt
uv pip show withoutbg
```

更新前保存旧依赖版本与模型 revision；更新后重新执行 `python test.py`。不要在未经兼容性测试的情况下覆盖正在生产使用的模型。Git 仓库只提交代码、文档和 `.env.example`，不提交 `.env`、虚拟环境、权重、输入输出图片及日志。

## 15. 上游项目与许可

- Python SDK: https://github.com/withoutbg/withoutbg-python
- Python 文档: https://withoutbg.com/docs/open-model/python
- PyPI: https://pypi.org/project/withoutbg/
- ONNX 权重: https://huggingface.co/withoutbg/withoutbg-openweights-onnx
- 原生 Mac 应用（独立方案）: https://github.com/withoutbg/withoutbg-mac

SDK 和模型权重的授权并不完全相同。模型组合包含第三方权重（例如 DINOv3、BiRefNet），分发及商用前请核对模型仓库 LICENSE、THIRD_PARTY_NOTICES.md 和各组件许可。本封装不代表 withoutBG 官方服务。
