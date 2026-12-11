# cc-objshard-lab

对象分片上传与完整性链（系统与存储）基线。

- 栈：Tornado 6.4.2 + 多页 HTML + 顶栏靛青胶囊 + SQLite
- 登录：admin / admin123（写口）；observer / admin123（只读）
- 端口：15300
- 主链：桶册登记 → 分片会话 → 分片落盘 → ETag链核验 → 合并完成 → 生命周期策略 → 出站签发

页面：桶册登记、分片会话、分片落盘、ETag链核验、合并完成、生命周期策略、出站签发。

```powershell
cd claude-workspace/cc-objshard-lab
docker compose up -d --build
```

浏览器打开 http://127.0.0.1:15300/login

自检：

```powershell
cd claude-workspace/scripts
python _baseline_thickness.py cc-objshard-lab
python _smoke_lab_access.py --dir ..\cc-objshard-lab
```

宿主测试（需 pytest）：

```powershell
cd claude-workspace/cc-objshard-lab
$env:PYTHONPATH = "backend"
python -m pytest tests -q
```

切口：分片会话、落盘摘要、组合 ETag、合并字节与生命周期中止/到期可在现有七页上继续加规则，不必另起编解码或区段映射。
