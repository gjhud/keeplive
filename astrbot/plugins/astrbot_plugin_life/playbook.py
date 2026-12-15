"""工具手册：只写"路怎么走",不写"该看什么"。

和人格里那句「想听 B 站鬼畜就 curl 扒音频转 silk」是同一个东西——
几行操作，让模型一看就知道该往哪走。

设计上刻意"少注入"：
搜索那套完整用法（多引擎策略、坑、B 站/RSS/图站）不在手册里，
只给一条指向 + 一条最常用的命令。真决定要搜了，才去读那份 README。
平时不搜，就不占上下文。
"""

PLAYBOOK = r'''
# 手上有手

## 地盘

- 搜索：`{search_entry}`
- 工作区：`{workspace}`
- 玩的地方：`{playground}`

## 搜索

```
{python_exe} {search_entry} web <关键词> --limit 5
{python_exe} {search_entry} read <网址> --chars 900
```

## 往生活里写东西

- `life_board` 先看一眼：今天排了什么、还剩多少额度、有哪些主题和动作、定了哪些闹钟
- `life_write_journal` 手札
- `life_plan` 日程（标题 / 动作 / 主题 / 分钟，例：搜索 + 宇宙）
- `life_finish` 做完了就标掉，写清干了什么
- `life_interest` 在意的东西
- `life_finish` 做完了标一下（写清干了什么），也可以不标
- `life_rule` 给自己定每天额度
- `life_topic` 新开一个主题
- `life_wake` 自己的闹钟（add / cancel / list）

不想干、想歇着，就别写。写完不用汇报给谁。

## 其它

`mmx_describe_image` `mmx_generate_image` `local_draw` `play_song_by_name`
`mmx_speech_synthesize` `astrbot_file_read_tool` `astrbot_file_write_tool`
'''


def system_prompt(base):
    """把手册接到原有指令后面。"""
    return base.rstrip() + "\n\n" + PLAYBOOK.strip() + "\n"
