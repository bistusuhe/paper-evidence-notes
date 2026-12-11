# 一次最小调用（虚构示例）

输入为同目录的 `source.txt`，它只用于演示接口。对 Agent 说：“给这段材料做章节笔记，列出误差、测量条件和未知项，保留证据。案例标识 demo-bench。” 本例输出语言为中文。没有组织方案例或对照答案。

在 Skill 根目录运行下列命令。脚本会将中间文件放入用户指定的工作目录。

```sh
python3 scripts/evidence.py index examples/source.txt /tmp/reading-demo/index.json
python3 examples/demo.py /tmp/reading-demo/index.json /tmp/reading-demo/ledger.json
python3 scripts/evidence.py check /tmp/reading-demo/ledger.json /tmp/reading-demo/index.json
```

示例检查器输出：

```json
{"notes":2,"errors":[],"visual_review":[]}
```

最终笔记示意（本例的自定义接口，正式案例按各自契约）。索引按空行分块，每个小标题与其正文在同一块。

```json
{
  "case_id": "demo-bench",
  "input": "source.txt",
  "status": "成功",
  "sections": [
    {"title":"Acquisition","summary":"仅在遮阴台架上测量参考砝码，单位为克。","source":"source.txt §Acquisition, p1.b2"},
    {"title":"Repeatability","summary":"在 20 °C 的遮阴台架上重复测量 12 次，绝对误差的中位数为 2 g。","note":"N1","source":"source.txt §Repeatability, p1.b3"},
    {"title":"Scope","summary":"作者未评估室外漂移。","note":"N2","source":"source.txt §Scope, p1.b4"}
  ],
  "card":{"研究问题":"片段讨论台架测量的重复性（据章节标题概括）","研究对象":"参考砝码","测量条件":"遮阴台架，20 °C，12 次重复","主要发现":"绝对误差中位数 2 g，见 N1","局限":"室外漂移未评估，见 N2"},
  "search":[{"term":"绝对误差中位数","aliases":["median absolute error"],"notes":["N1"]}],
  "uncertainty":[{"field":"仪器型号","state":"未报告","scope":"所给片段，p1.b1–p1.b4"}],
  "changes":[]
}
```

复核错误路径：在工作目录的 ledger.json 中将第一条证据短引里的 `2 g` 改成 `20 g`，重新执行 check。它应报告 N1 的短引不在 p1.b3，退出码 1。若仅改笔记中的结论而不改短引，字面检查不能发现错误，此时需要回读原文判断。
