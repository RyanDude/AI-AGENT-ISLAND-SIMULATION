Qwen2.5-7B-Instruct  |  Apple Silicon Mac  |  llama.cpp b13523
解压后双击 Run-Qwen7B.command。如果系统没有保留执行权限，在终端输入 bash 和一个空格，把脚本拖入终端并回车。请先检查脚本内容，系统拦截时不要关闭系统安全保护。
首次联网下载约 4.7 GB，请预留 7 GB 空间。模型文件来自 Ollama 的 qwen2.5:7b，运行程序来自 llama.cpp 官方 GitHub Release，脚本验证两者的 SHA-256。相同文件后续复用。无需管理员权限。
启动后在 http://127.0.0.1:8087 聊天。只监听本机，无 API 密钥，本机其他程序也可访问。终端按 Ctrl+C 停止。不设置开机启动、不微调、不添加跨会话记忆。浏览器可能保存聊天记录。
文件保存在 ~/Library/Application Support/TabulaRasa/Qwen7B 。要卸载，停止服务后移除该专用目录和解压目录即可。
本地接口兼容 OpenAI Chat Completions，base_url 为 http://127.0.0.1:8087/v1 ，model 为 qwen2.5-7b。上下文 4096 tokens。
实验复测请在解压后的目录中打开终端，服务启动后执行
curl -sS http://127.0.0.1:8087/v1/chat/completions -H 'Content-Type: application/json' --data-binary @prompt.json
prompt.json 是独立提问，response.json 是 Linux CPU 实测返回。固定随机种子也不保证不同硬件结果一致。单次问答只能展示输出倾向。Mac 端未实机测试。
模型说明 https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
推理程序 https://github.com/ggml-org/llama.cpp/releases/tag/b13523
