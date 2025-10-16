# whisper 项目 Docker 及文件传输常见问题与解答

---

## 1. Whisper ONNX 导出参数说明
- `--model_type`：模型类型（如 tiny, base, small, medium, large），影响识别能力和资源消耗。
- `--n_mels`：梅尔频率数，默认 80，一般无需修改。
- `--output_dir`：导出 ONNX 模型保存路径。
- 导出的模型可识别任意长度语音，但需分段处理，输入格式需正确。

## 2. 语音少于 30 秒能否识别？
- 可以，Whisper 会自动补零或裁剪，pad_or_trim 保证输入长度。

## 3. Docker 基本操作
- 拉取镜像：`docker pull 镜像名:标签`
- 运行容器：`docker run -it --name 容器名 镜像名:标签`
- 进入容器：`docker exec -it 容器名 bash`

## 4. 容器与主机文件互传
- 从容器取文件：`docker cp 容器名:容器内路径 本地路径`
- 复制文件夹：`docker cp 容器名:容器内路径 本地路径`

## 5. 容器名冲突与结束容器
- 停止容器：`docker stop 容器名`
- 删除容器：`docker rm 容器名`
- 删除镜像：`docker rmi 镜像名:标签`

## 6. 重新进入已退出容器
- 重新启动：`docker start 容器名`
- 进入终端：`docker exec -it 容器名 bash`
- 若容器无法保持运行，建议新建容器。

## 7. 主机文件夹复制到容器
- 已运行容器：`docker cp 本地文件夹路径 容器名:容器内目标路径`
- 新建容器挂载卷：`docker run -it -v 本地路径:容器路径 镜像名 bash`

## 8. 查看容器网络信息
- 查看网络详情：`docker network inspect bridge`
- 查看容器网络：`docker inspect 容器名`
- 查看容器 IP：`docker inspect -f "{{ .NetworkSettings.IPAddress }}" 容器名`

## 9. 改变容器 IP 地址
- 创建自定义网络：`docker network create --subnet=192.168.10.0/24 mynet`
- 运行容器指定 IP：`docker run -it --net mynet --ip 192.168.10.199 镜像名 bash`

## 10. 保存容器内容
- 提交为新镜像：`docker commit 容器名 新镜像名:标签`
- 用 docker cp 导出文件，或挂载卷持久化。

## 11. 容器与 RK3588 互传文件
- 推荐挂载主机目录，主机与 RK3588 用 scp/smb/nfs 等工具互传。
- 容器内可用 scp/sftp 工具直接传输。

## 12. Docker 网络不存在错误
- 先用 `docker network create` 创建网络，再用 `--net 网络名 --ip` 指定 IP。

## 13. RK3588 ping 容器 IP 不通
- Docker 虚拟网络与物理网段隔离，建议用端口映射或 host 网络模式。

## 14. 端口映射方法
- 启动容器：`docker run -it -p 主机端口:容器端口 镜像名`
- 外部设备访问主机 IP 的端口。

## 15. ping 端口错误
- ping 只能测试 IP，不能测试端口。
- 用 curl 或 telnet 测试端口。

## 16. 检查容器服务与端口
- 进入容器：`docker exec -it 容器名 bash`
- 检查进程：`ps aux`
- 检查端口监听：`netstat -tuln`
- 查看端口映射：`docker ps`
- 检查主机防火墙。

## 17. 容器端口映射已成功
- `docker ps` 显示 `0.0.0.0:8080->8000/tcp`，说明端口映射正确。

## 18. 网页无法访问
- 检查服务是否启动并监听 0.0.0.0:8000。
- 检查主机防火墙。
- 检查服务日志。

## 19. curl Empty reply from server
- 服务未启动或监听地址错误。
- 服务未处理请求或返回空响应。

## 20. 容器无服务进程
- 需在容器内启动应用服务并监听端口。

## 21. Flask 文件下载服务示例
```python
from flask import Flask, send_from_directory
import os

app = Flask(__name__)
SHARE_DIR = "/app/share"

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(SHARE_DIR, filename, as_attachment=True)

@app.route('/list')
def list_files():
    files = os.listdir(SHARE_DIR)
    return "\n".join(files)

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=8000)
```
- RK3588 命令行查看文件列表：`curl http://主机IP:8080/list`
- 下载文件：`wget http://主机IP:8080/download/文件名`

## 22. 404 NOT FOUND 问题
- 文件名或路径错误，先用 `/list` 接口确认文件名。

---

> 本文档自动整理自 VS Code Copilot 聊天记录。
