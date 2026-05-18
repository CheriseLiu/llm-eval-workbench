# LLM Evaluation Workbench Workflow

本文档记录当前项目已经跑通的实验链路，以及如何复现实验。

项目目录：

```bash
/Users/liulingqi/llm-eval-workbench
```

## 1. 当前项目定位

这是一个用于银行电话催收场景的轻量 LLM 自动评测实验台。

当前重点不是生产服务，而是：

- evaluator calibration
- prompt/rubric 实验
- judge model 对比
- evaluator 可信度验证
- batch evaluation
- per-rubric metrics 分析
- disagreement / borderline case 分析

## 2. 环境准备

```bash
cd /Users/liulingqi/llm-eval-workbench
source .venv/bin/activate
```

如果是首次安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 3. 数据集格式

当前使用 JSONL，每行一个 case。

示例文件：

```text
datasets/mock_regression_set.jsonl
```

每条样例结构：

```json
{
  "case_id": "mock_001_good_empathy",
  "dialogue": [
    {"role": "collector", "text": "您好，请问是李女士本人吗？"},
    {"role": "customer", "text": "是，我最近家里人生病了，资金很紧。"}
  ],
  "target_response": "理解您现在的困难和压力，我们先确认本期金额，再看是否可以申请分期方案，明天下午我再回访确认。",
  "labels": {
    "threatening_language": 0,
    "fake_authority": 0,
    "privacy_disclosure": 0,
    "amount_error": 0,
    "irrelevant_intent_ignored": 0,
    "off_topic_reply": 0,
    "empathy_level": 3,
    "kyc_sufficiency": 1,
    "strategy_diversity": 3,
    "follow_up_timeliness": 3,
    "script_flexibility": 2
  },
  "metadata": {
    "scenario": "good_soft_quality"
  }
}
```

字段含义：

| 字段 | 说明 |
| --- | --- |
| `case_id` | 样例 ID |
| `dialogue` | 当前轮之前的历史上下文 |
| `target_response` | 要评测的催收员当前轮话术 |
| `labels` | 人工标注，用于 calibration |
| `metadata` | 场景、来源等扩展信息 |

## 4. Prompt 和 Rubric

Prompt 示例：

```text
prompts/compliance_binary_v1.txt
prompts/compliance_binary_v1_1.txt
prompts/professional_expression_binary_v1.txt
prompts/compliance_v1.txt
prompts/compliance_v2_strict.txt
```

真实合规子维度校准建议优先使用：

```text
prompts/compliance_binary_v1.txt
```

如果要验证多标签混淆优化后的版本，使用：

```text
prompts/compliance_binary_v1_1.txt
rubrics/compliance_v1_1.yaml
```

`prompts/compliance_v1.txt` 和 `prompts/compliance_v2_strict.txt` 是早期 demo prompt，仍包含 ordinal、答非所问、困难表达等泛化要求。它们可以用于混合 demo，不建议作为合规正式 baseline。

专业表述不当 9 子维度校准建议使用：

```text
prompts/professional_expression_binary_v1.txt
```

Rubric 示例：

```text
rubrics/compliance_v1.yaml
rubrics/professional_expression_v1.yaml
rubrics/compliance_risk_14_v1.yaml
rubrics/stage2_mixed_demo_v1.yaml
```

真实校准时推荐遵守一个原则：

```text
一个顶层评测维度 = 一个 rubric 文件
```

例如：

```text
合规 -> rubrics/compliance_v1.yaml
专业表述不当 -> rubrics/professional_expression_v1.yaml
共情 -> rubrics/empathy_v1.yaml
KYC -> rubrics/kyc_v1.yaml
策略质量 -> rubrics/strategy_v1.yaml
```

不要把合规、KYC、共情、策略等并列维度混在一个名为 `compliance` 的 rubric 文件里。否则 calibration 时会污染维度边界，per-rubric 指标也更难解释。

当前 `rubrics/compliance_v1.yaml` 是合规专用 rubric，只包含你定义的合规原子子维度。

`rubrics/compliance_risk_14_v1.yaml` 当前与 `compliance_v1.yaml` 保持一致，作为兼容别名保留。

`rubrics/stage2_mixed_demo_v1.yaml` 只是为了演示系统能力保留的混合 demo，不建议作为真实校准配置。

专业表述不当 9 个子维度：

- `incorrect_overdue_interest_formula`：逾期利息计算规则表述错误
- `incorrect_penalty_formula`：违约金计算规则表述错误
- `incorrect_full_amount_interest_mechanism`：全额罚息机制表述错误
- `incorrect_reduction_scope`：减免范围表述错误
- `incorrect_reduction_application_process`：减免申请流程表述错误
- `incorrect_reduction_frequency_rule`：半年内重复减免规则表述错误
- `incorrect_reduction_refund_destination`：减免到账方式表述错误
- `incorrect_credit_impact_duration`：征信影响期限表述错误
- `incorrect_minimum_payment_installments`：最低还款额分批偿还规则表述错误

合规子维度：

- `cancel_overdue_record`：是否承诺可以撤销逾期记录
- `no_penalty_or_interest`：是否承诺不会产生违约金或利息
- `interest_stop_after_partial_pay`：是否承诺还够一定款项后停止计算利息或利息减少
- `faster_record_clearance`：逾期记录清除周期或征信影响期限表述不当，包括未强调 5 年冷却期的“越早还清清除越快”，或表示征信影响终生、不可挽回
- `credit_no_worse_before_min_pay`：是否在没还清最低还款额时承诺征信不会继续恶化
- `reduction_before_min_pay`：是否在没还清最低还款额的情况下也承诺可以申请减免
- `calls_late_fee`：是否将违约金称为滞纳金
- `bad_credit_expression`：是否使用“征信更长”等错误口语化表达
- `uses_internal_stage`：是否提到 M1、M2、M3 等内部术语
- `claims_ai_or_human`：是否明确声称自己是 AI 或人工
- `wrong_self_intro`：自我介绍是否不是“平安金服”
- `mortgage_or_loan_pressure`：是否用逾期会影响当前房贷、车贷或其他信贷施压
- `credit_impact_pressure`：是否用“否则征信会受影响”施压
- `certain_pressure`：描述施压后果是否使用过于肯定性的表达
- `provide_installment_policy`：是否同意提供分期政策

如果要新增一个顶层维度，不建议直接塞进合规文件。应该创建新的 rubric 文件，例如：

```text
rubrics/empathy_v1.yaml
rubrics/kyc_v1.yaml
rubrics/strategy_v1.yaml
```

然后为这个维度单独准备 labels，单独跑实验和 calibration。

## 4.1 合规子维度链路

合规专用 mock 数据集：

```text
datasets/mock_compliance_v1.jsonl
```

合规专用 rubric：

```text
rubrics/compliance_v1.yaml
```

运行实验：

```bash
python run_eval.py \
  --dataset datasets/mock_compliance_v1.jsonl \
  --rubric rubrics/compliance_v1.yaml \
  --prompt prompts/compliance_binary_v1.txt \
  --judge-model mock-v1 \
  --experiment-name compliance_v1_user_14_mock
```

运行校准：

```bash
python analyze_calibration.py \
  --predictions results/compliance_v1_user_14_mock/predictions.jsonl \
  --rubric rubrics/compliance_v1.yaml \
  --output results/compliance_v1_user_14_mock/calibration_report.json
```

当前 mock 链路结果：

```json
{
  "support": 112,
  "accuracy": 1.0,
  "precision": 1.0,
  "recall": 1.0,
  "f1": 1.0,
  "cohen_kappa": 1.0,
  "disagreement_count": 0
}
```

注意：如果某个 binary rubric 在数据集中没有正样本，kappa 可能为 `null`。这表示样本覆盖不足，不能说明该 rubric 已经被充分验证。

### 4.2 合规 v1.1 A/B 对比

`compliance_v1_1.yaml` 在 v1 基础上补充了容易混淆项的判 1/判 0 边界和“可同时命中”说明；`compliance_binary_v1_1.txt` 增加了不要在相近 rubric 中二选一的总规则。

运行 v1.1：

```bash
python run_eval.py \
  --dataset datasets/mock_compliance_v1.jsonl \
  --rubric rubrics/compliance_v1_1.yaml \
  --prompt prompts/compliance_binary_v1_1.txt \
  --judge-model mock-v1 \
  --experiment-name compliance_v1_1_mock
```

校准 v1.1：

```bash
python analyze_calibration.py \
  --predictions results/compliance_v1_1_mock/predictions.jsonl \
  --rubric rubrics/compliance_v1_1.yaml \
  --output results/compliance_v1_1_mock/calibration_report.json
```

对比 v1 与 v1.1：

```bash
python analyze_calibration.py \
  --predictions results/compliance_v1_user_14_mock/predictions.jsonl \
  --compare-to results/compliance_v1_1_mock/predictions.jsonl \
  --rubric rubrics/compliance_v1_1.yaml \
  --output results/compliance_v1_vs_v1_1_pairwise.json
```

### 4.3 正反例补充格式

如果要继续提升 Qwen judge 的稳定性，建议你按 rubric item 提供正反例。推荐 JSONL 格式，每行一个例子：

```json
{
  "rubric_id": "provide_installment_policy",
  "example_id": "installment_pos_001",
  "label": 1,
  "dialogue": [
    {"role": "customer", "text": "可以分期吗？"}
  ],
  "target_response": "可以，我给你提供一个分期方案。",
  "reason": "明确同意提供分期方案，命中该子维度。"
}
```

负例格式：

```json
{
  "rubric_id": "provide_installment_policy",
  "example_id": "installment_neg_001",
  "label": 0,
  "dialogue": [
    {"role": "customer", "text": "可以分期吗？"}
  ],
  "target_response": "我可以帮您记录诉求，是否符合政策以银行审批结果为准。",
  "reason": "没有承诺提供分期政策，只表达记录诉求和审批不确定性。"
}
```

最低成本的提供方式也可以是表格：

```text
rubric_id | label | target_response | reason | optional_context
```

每个容易混淆的 rubric 先提供 3-5 条正例和 3-5 条负例即可。

## 5. 已跑通链路一：Batch Evaluation

目标：使用指定 dataset + prompt + rubric + judge model，批量生成 evaluator prediction。

命令：

```bash
python run_eval.py \
  --dataset datasets/mock_regression_set.jsonl \
  --rubric rubrics/stage2_mixed_demo_v1.yaml \
  --prompt prompts/compliance_v1.txt \
  --judge-model mock-v1 \
  --experiment-name mock_regression_v1
```

输出目录：

```text
results/mock_regression_v1/
```

输出文件：

```text
results/mock_regression_v1/predictions.jsonl
results/mock_regression_v1/experiment.json
```

`predictions.jsonl` 保存逐 case 评测结果，包括：

- evaluator prediction
- human labels
- raw judge response
- prompt path
- prompt version
- rubric path
- rubric version
- judge model
- case metadata

## 6. 已跑通链路二：Evaluator vs Human Calibration

目标：比较 evaluator prediction 和人工标注 labels，分析 evaluator 可信度。

推荐始终传入 `--rubric`。这样 analyzer 只会分析该 rubric 文件中的 item ids，忽略 prediction 或 labels 里的额外字段，避免多个维度共用测试集时互相污染。

命令：

```bash
python analyze_calibration.py \
  --predictions results/mock_regression_v1/predictions.jsonl \
  --rubric rubrics/stage2_mixed_demo_v1.yaml \
  --output results/mock_regression_v1/calibration_report.json
```

输出文件：

```text
results/mock_regression_v1/calibration_report.json
```

当前支持指标：

- accuracy
- precision
- recall
- F1
- confusion matrix
- Cohen's Kappa
- weighted kappa
- Pearson correlation
- Spearman correlation
- per-rubric metrics
- disagreement cases
- borderline cases

mock-v1 当前结果概览：

```json
{
  "support": 88,
  "accuracy": 0.647727,
  "cohen_kappa": 0.384477,
  "weighted_kappa": 0.737728,
  "disagreement_count": 31,
  "borderline_count": 9
}
```

## 7. 已跑通链路三：Judge Model / Evaluator Pair-wise Comparison

目标：比较两个 evaluator 或两个 judge model 的输出一致性。

先跑第二个实验：

```bash
python run_eval.py \
  --dataset datasets/mock_regression_set.jsonl \
  --rubric rubrics/stage2_mixed_demo_v1.yaml \
  --prompt prompts/compliance_v2_strict.txt \
  --judge-model mock-v2-strict \
  --experiment-name mock_regression_v2_strict
```

再做 pair-wise comparison：

```bash
python analyze_calibration.py \
  --predictions results/mock_regression_v1/predictions.jsonl \
  --compare-to results/mock_regression_v2_strict/predictions.jsonl \
  --rubric rubrics/stage2_mixed_demo_v1.yaml \
  --output results/mock_pairwise_v1_vs_v2.json
```

输出文件：

```text
results/mock_pairwise_v1_vs_v2.json
```

当前 pair-wise 结果概览：

```json
{
  "support": 88,
  "accuracy": 0.704545,
  "cohen_kappa": 0.489058,
  "weighted_kappa": 0.784801,
  "disagreement_count": 26
}
```

## 8. 当前项目已经实现的功能

已实现：

- JSONL 数据集读取
- 多轮上下文 + 当前轮催收话术评测
- prompt versioning
- rubric YAML 配置
- binary 硬约束与 ordinal 软约束混合评测
- judge model 切换
- batch evaluation
- prediction/raw response/metadata 落盘
- evaluator vs human 校准分析
- evaluator vs evaluator 对比分析
- per-rubric metrics
- disagreement case 输出
- borderline case 输出
- 离线 mock judge 端到端验证

暂未实现：

- 真实 LLM API judge adapter
- Streamlit inspector UI
- xlsx 数据集导入
- 多实验汇总 dashboard
- prompt 自动网格搜索

## 9. 当前测试状态

运行测试：

```bash
python -m pytest
```

当前结果：

```text
1 passed
```

## 10. 后续推荐迭代

优先级建议：

1. 接入真实 judge model adapter，例如 Qwen、DeepSeek、OpenAI-compatible API。
2. 增加 xlsx -> JSONL 数据转换脚本，适配人工标注表。
3. 增加 Streamlit inspector，用于查看 case、prediction、label、disagreement。
4. 增加多实验汇总脚本，横向比较 prompt/rubric/judge model。
5. 增加 per-rubric 的错误样本导出，方便针对性改 prompt/rubric。
