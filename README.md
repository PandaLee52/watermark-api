# 视频去水印服务 API

## 功能
- 上传视频
- AI自动检测水印/字幕区域
- FFmpeg delogo滤镜去除水印
- 下载处理后的视频

## 部署方式

### 方式一：Render部署（推荐）

1. 访问 https://render.com 并登录
2. 点击 "New +" -> "Web Service"
3. 连接GitHub仓库：`https://github.com/PandaLee52/watermark-api`
4. 选择 "Docker" 环境
5. 点击 "Deploy Web Service"
6. 等待部署完成后，访问 `https://your-service.onrender.com/health`

### 方式二：本地运行

```bash
# 克隆仓库
git clone https://github.com/PandaLee52/watermark-api.git
cd watermark-api

# 安装依赖
pip install -r requirements.txt

# 运行服务
python server.py

# 访问 http://localhost:5000
```

## API接口

### 健康检查
```
GET /health
返回: {"status": "healthy", "opencv": true}
```

### 上传视频
```
POST /upload
Body: multipart/form-data, key: video
返回: {"task_id": "xxx", "video_info": {"width": 1920, "height": 1080}}
```

### 检测水印
```
POST /detect
Body: {"task_id": "xxx"}
返回: {"regions": [{"x": 100, "y": 800, "width": 800, "height": 100}], "count": 1}
```

### 去除水印
```
POST /remove
Body: {"task_id": "xxx", "regions": [{"x": 100, "y": 800, "width": 800, "height": 100}]}
返回: {"status": "done", "download_url": "/download/xxx"}
```

### 下载视频
```
GET /download/<task_id>
返回: 处理后的视频文件
```
