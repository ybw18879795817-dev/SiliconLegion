# Feishu 想法捕获 Skill

当通过飞书收到用户碎碎念时，自动调用 `add_idea_record` 将内容写入多维表格。

## 触发条件

收到飞书消息，且内容看起来像是一个"选题想法"、"脚本构思"、"内容灵感"时触发。

识别关键词：
- 写个、本子、脚本、稿子
- 拍个、视频、内容创作
- 想聊、讨论一下

## 工具定义

AI 应该调用以下命令（通过 `exec` 工具）：

```bash
python3 ~/SiliconLegion/skills/active/idea.py "用户输入的完整内容"
```

或者直接调用底层函数：

```bash
python3 -c "
import sys
sys.path.append('~/SiliconLegion/core')
from feishu_client import add_idea_record
add_idea_record('$用户消息', title='自动捕获')
"
```

## 执行流程

1. 收到飞书消息
2. 识别为"选题想法"
3. 调用 `idea.py` 脚本
4. 脚本会：
   - 调用 LLM 提炼选题
   - 写入飞书多维表格
   - 返回成功状态
5. AI 回复用户："已收到，已入库"

## 注意

- 如果用户只是在聊天（不谈创作），不要触发
- 确认写入成功后再回复用户
- 表格位置：`~/SiliconLegion/config/capture_idea_feishu.json` 中配置
