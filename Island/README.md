# 雨汐岛 · Tabula Rasa 01

Apple Silicon Mac，Python 3.8 以上。若花园仍占用 18087，先在它的终端按 Ctrl+C。完整解压，双击 Run-Island.command，或在解压目录用 bash Run-Island.command。启动器复用 ~/Library/Application Support/TabulaRasa/Qwen7B 内校验通过的 llama.cpp 与 Qwen2.5-7B-Instruct Q4_K_M。缺少或校验失败才联网下载。未包含模型。

浏览器打开 http://127.0.0.1:18088/ 可以点七个地点和筛选居民。关网页不停止世界。终端 Ctrl+C 停止，下次自动续存。推理未完成时退出可能要等模型返回。运行时约 10 秒一小时，4 分钟一天，5 天一季。电脑睡眠和程序停止期间不补算。

## 观察边界

两位居民共享冻结的 7B，轮流推理。各自从新经历开始，只保留名字，不导入旧日记、花园或 LoRA。每次能看到当地实况、可用动作、自己的最近 8 条经历和 3 条自述。说话仅传给在场者，包含休息中的居民。看地图的人可以看到全岛。默认行动间隔至少两小时，休息六小时。模型思考时世界照常变化，因此决定执行前会重新检查。失败会记入经历。格式或连接错误只会重试。

草木需要日照、土壤水分、温度和养分。水位高会封渡。两份木材可以制斧加快拾木，四份建屋存果。地上果实会减少。没有饥饿、取暖、死亡或任务奖励。模型可能编出动机，不能据此推断它理解岛上的机制。可选动作本身会泄露一些条件，列表顺序也可能影响选择。

## 本地文件

在 ~/Library/Application Support/TabulaRasa/Qwen7B/Evolva-Island 下，world.json 保存当前状态与各自最近 40 条经历和自述。decisions.jsonl 追加记录局部观察、请求、原始回复和执行结果，长期运行会增长。文件对这台 Mac 的当前用户可读，页面不展示私人笔记。模型只能返回预设动作和文本。备份请停止后复制整个存档目录。可用 python3 check.py 单独测试规则，不接触存档。


cat "${HOME}/Library/Application Support/TabulaRasa/Qwen7B/Evolva-Island/world.json"