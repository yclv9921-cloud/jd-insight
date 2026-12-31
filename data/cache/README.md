# LLM 缓存目录

Qwen 抽取结果按 `模型 + prompt hash + JD 文本` 缓存到本目录，便于中断续跑和复现。

- `.gitignore` 默认忽略缓存内容；
- 失败日志：`data/cache/llm/errors.log`；
- 需要重跑时使用：

```powershell
python run.py extract --force
```
