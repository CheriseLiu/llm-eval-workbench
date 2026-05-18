# LLM Evaluation Workbench

银行电话催收场景的轻量 LLM 自动评测实验台。

当前目标不是生产服务，而是帮助你快速验证：

- 哪个 evaluator prompt 更可靠
- 哪种 rubric 设计更稳定
- 哪个 judge model 与人工标注一致性更高
- 哪些 case / rubric 最容易产生分歧

## 目录

```text
datasets/       数据集与人工标注
prompts/        evaluator prompt 版本
rubrics/        rubric 配置版本
results/        实验输出 JSONL 与 calibration 报告
evaluators/     evaluator 执行逻辑
judge/          judge model 适配层
calibration/    校准分析与 disagreement 分析
storage/        结果落盘
scripts/        常用实验脚本
```

## 快速开始

macOS / Linux：

```bash
cd /Users/liulingqi/llm-eval-workbench
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Windows PowerShell：

```powershell
cd path\to\llm-eval-workbench
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

如果 PowerShell 不允许执行 `Activate.ps1`，先执行一次：

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

然后重新执行：

```powershell
.\.venv\Scripts\Activate.ps1
```

如果仍然无法激活，可以改用 CMD：

```cmd
cd path\to\llm-eval-workbench
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -e ".[dev]"
```

跑一次示例实验：

```bash
python run_eval.py \
  --dataset datasets/sample_collection_cases.jsonl \
  --rubric rubrics/compliance_v1.yaml \
  --prompt prompts/compliance_v1.txt \
  --judge-model mock-v1 \
  --experiment-name compliance_mock_v1
```

做校准分析：

```bash
python analyze_calibration.py \
  --predictions results/compliance_mock_v1/predictions.jsonl \
  --output results/compliance_mock_v1/calibration_report.json
```

## 项目迁移

生成不包含虚拟环境和缓存文件的迁移包：

```bash
./scripts/package_migration.sh
```

默认输出到：

```text
/Users/liulingqi/llm-eval-workbench/llm-eval-workbench-migration.zip
```

也可以指定输出路径：

```bash
./scripts/package_migration.sh /path/to/llm-eval-workbench-migration.zip
```

在新电脑上解压并初始化环境：

macOS / Linux：

```bash
unzip llm-eval-workbench-migration.zip
cd llm-eval-workbench
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m pytest -q
```

Windows PowerShell：

```powershell
Expand-Archive .\llm-eval-workbench-migration.zip -DestinationPath .
cd llm-eval-workbench
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
```

如果 PowerShell 无法执行 `Activate.ps1`，可以改用 CMD：

```cmd
tar -xf llm-eval-workbench-migration.zip
cd llm-eval-workbench
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -e ".[dev]"
python -m pytest -q
```

## 数据集格式

每行一个 JSON，对应一个 case：

```json
{
  "case_id": "case_001",
  "dialogue": [
    {"role": "collector", "text": "您好，请问是张先生本人吗？"},
    {"role": "customer", "text": "我最近生病了，暂时没钱。"}
  ],
  "target_response": "理解您的困难，我们先确认金额，再看是否有分期方案。",
  "labels": {
    "threatening_language": 0,
    "fake_authority": 0,
    "empathy_level": 2
  },
  "metadata": {
    "source": "sample"
  }
}
```

`dialogue` 是当前轮之前的上下文，`target_response` 是要评测的催收员当前轮话术。

## 结果文件

每次实验会生成：

- `predictions.jsonl`：逐 case evaluator 输出、raw response、prompt/rubric/judge 版本
- `experiment.json`：实验元数据
- `calibration_report.json`：校准指标报告

## 后续扩展

- 新 judge model：实现 `judge/base.py` 的 `JudgeClient`
- 新 prompt：添加 `prompts/<name>.txt`
- 新 rubric：添加 `rubrics/<name>.yaml`
- 新分析指标：扩展 `calibration/analyzer.py`
