"""withoutBG 本地图片抠图 HTTP API。"""
import io
import logging
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
MODEL_PATH = Path(os.getenv('WITHOUTBG_MODEL_PATH', './models/withoutbg-openweights/withoutbg-open-weights.onnx'))
if not MODEL_PATH.is_absolute():
    MODEL_PATH = BASE_DIR / MODEL_PATH
os.environ['WITHOUTBG_MODEL_PATH'] = str(MODEL_PATH)
os.environ.setdefault('HF_HUB_OFFLINE', '1')

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image, ImageOps
from withoutbg import WithoutBG

HOST = os.getenv('HOST', '127.0.0.1')
PORT = int(os.getenv('PORT', '7870'))
MAX_UPLOAD_SIZE = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
MODEL_FILES = (
    'withoutbg-open-weights-backbone.onnx',
    'birefnet-general.onnx',
    'withoutbg-open-weights-stroke-edit.onnx',
    'withoutbg-open-weights.onnx.json',
)
model = None
model_lock = threading.Lock()
logger = logging.getLogger('uvicorn.error')


def check_model_files():
    files = [MODEL_PATH, *(MODEL_PATH.parent / name for name in MODEL_FILES)]
    missing = [str(p) for p in files if not p.is_file() or p.stat().st_size == 0 or Path(str(p) + '.aria2').exists()]
    if missing:
        raise RuntimeError('模型文件缺失或下载未完成，请执行 bash download_models.sh: ' + ', '.join(missing))


@asynccontextmanager
async def lifespan(app):
    global model
    check_model_files()
    start = time.perf_counter()
    model = WithoutBG.open_weights()
    logger.info('模型对象初始化完成: %.2fs（首次推理可能继续加载权重）', time.perf_counter() - start)
    try:
        yield
    finally:
        model = None


app = FastAPI(title='withoutBG Local API', version='1.0.0', lifespan=lifespan)


@app.get('/health')
def health():
    return {'status': 'ok', 'model_initialized': model is not None,
            'model': 'withoutBG Open Weights', 'backend': 'ONNX Runtime (default CPU)',
            'model_path': str(MODEL_PATH)}


def process_image(file: UploadFile, mode: str):
    if model is None:
        raise HTTPException(503, '模型尚未初始化')
    data = file.file.read(MAX_UPLOAD_SIZE + 1)
    if not data:
        raise HTTPException(400, '图片不能为空')
    if len(data) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, '图片不能超过 20 MiB')
    start = time.perf_counter()
    # 将解码和推理均串行化，以控制 M5 16GB 的内存压力。
    with model_lock:
        try:
            with Image.open(io.BytesIO(data)) as src:
                if src.width * src.height > MAX_PIXELS:
                    raise HTTPException(413, '图片不能超过 4000 万像素')
                image = ImageOps.exif_transpose(src).convert('RGB')
        except HTTPException:
            raise
        except Image.DecompressionBombError:
            raise HTTPException(413, '图片像素数超过安全限制')
        except Exception:
            raise HTTPException(400, '无法解析图片')
        try:
            result = model.remove_background(image).convert('RGBA')
            if mode == 'mask':
                result = result.getchannel('A')
            elif mode == 'white':
                bg = Image.new('RGBA', result.size, (255, 255, 255, 255))
                bg.alpha_composite(result)
                result = bg.convert('RGB')
            buffer = io.BytesIO()
            result.save(buffer, format='PNG')
        except Exception:
            logger.exception('模型推理失败')
            raise HTTPException(500, '模型推理失败，请检查服务端日志')
    elapsed = time.perf_counter() - start
    logger.info('处理完成: %s, %s, %.2fs', file.filename, mode, elapsed)
    return Response(content=buffer.getvalue(), media_type='image/png', headers={
        'X-Process-Time': f'{elapsed:.3f}', 'X-Image-Width': str(result.width),
        'X-Image-Height': str(result.height)})


@app.post('/api/remove')
def remove_background(file: UploadFile = File(...)):
    return process_image(file, 'remove')


@app.post('/api/mask')
def generate_mask(file: UploadFile = File(...)):
    return process_image(file, 'mask')


@app.post('/api/white')
def white_background(file: UploadFile = File(...)):
    return process_image(file, 'white')


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT, workers=1)
