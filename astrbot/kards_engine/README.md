# kards_engine

QQ 模拟 KARDS 对局插件的规则引擎核心。基于本地 `C:\Users\Administrator\Desktop\规则参考.txt`。不修改 `kards_match`、`bilikards`，不删除任何文件，不联网依赖官网。

## 本地卡池

- `C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_cards.json`（优先，张数实时读取不硬编码；当前 1665 张；含27张 `OnlySpawnable` 天气牌, 不能构筑）
- `C:\Users\Administrator\Documents\默认项目\data\plugins\bilikards\deck_cards.json`（fallback）
- `kards_match` `_cards_search` 也读 `C:\Users\Administrator\Documents\默认项目\data\plugin_data\bilikards\deck_cards.json`。
- `kards_match` `_cards_search` 普通搜索不区分大小写，`:ID:` 区分大小写，输出原始 `CARD_JSON`，`NO_TRUNCATION true`。

卡牌 schema：root `meta/cards`；`cards` dict；list `[card_id,name_zh,name_en,faction,card_type,rarity,kredits,operation_cost,attack,defense,description,keywords,tags]`。`countermeasure` 归一化 `counterorder`。空 `rarity`=衍生牌/token。`MAX_COPIES={"Standard":4,"Limited":3,"Special":2,"Elite":1}`。完整卡面效果不自动猜测，保留 raw `description`，需要 `Effect` 显式接入。

## 规则映射

- 卡牌类型：`infantry`, `tank`, `artillery`, `fighter`, `bomber`, `order`, `counterorder`, `weather`。
- token：无稀有度；不能构筑；可对局获得；`out_of_deck`。
- K：`natural_slots=1 + each turn cap12`, `extra_slots`, `slots cap24`, turn start `k=slots`.
- 抽牌：first player turn1 no draw; both draw turn start; second first `5+1=6`; `MAX_HAND=9`; hand full -> discard; mulligan once any number.
- 卡组：standard 40 total including HQ; `bilikards` 39 stored + HQ; `kards_match` simplified 39 main + HQ; `MAIN_MIN=28`, `ALLY_MAX=12`; nation + `exile` + `allowed_nations`.
- 阵线：`friendly_support`, `front`, `enemy_support`; target unit+HQ; HQ no attack/move; HQ defense20 max99.
- 攻击：infantry/tank adjacent + same front; artillery/fighter/bomber cross; guard infantry/tank/fighter only guarded; artillery/bomber ignore guard; no friendly attack; only tank move+attack; no action first turn unless `闪击`; `奋战` two attacks; artillery no extra limit.
- 反击：infantry/tank/fighter both; artillery deals not takes; bomber no counter but fighter can counter; `冲击` no counter and remove; `重甲X` reduces incoming attack/counter max3; `伏击` counter first once; `烟幕` cannot be attacked removed after attack; `压制`; `抑制`.
- 反制指令：friendly activate not use; enemy trigger use; untriggered reactivate; activation order; `拦截` first; `误伤` before `西苏精神`; order `部署<反制<主动<指令`; passive after; ties left-to-right/front-to-back/explicit.
- 能力：`闪击`,`奋战`,`守护`,`烟幕`,`冲击`,`重甲X`,`伏击`,`压制`,`抑制`,`情报X`,`流亡`,`老兵`,`协力`,`收缴`,`隐蔽`,`动员`,`山地`,`部署`,`亡计`,`预报`,`撤退`,`转换`,`天气`,`复制`,`士气伤害`.
- 士气伤害：`协力` or empty deck draw; own HQ -n; n increments.
- 隐蔽：deployment reveals only K; can't be affected by orders/counterorders except `矛尖`/`袭击落点`; can attack/move/attacked; action cost1; reveal after attack/attacked.
- `亡计` on destroyed; `部署` on use; `老兵` needs card face; `动员` extra effect card-specific; `收缴` `salvaged` copy cost<=3 atk1 def1 effects same nation salvager; `转换` A removed B same position; `复制` original stats/effects/marks.
- 预报：direction `blue_sky/mist/gale`; `2K/4K/6K`; next friendly after draw; hand max applies; special `蓝天/薄雾/狂风`; normal weather once per turn; `WEATHER_RULE_CONFLICT`.
- 胜负：destroy enemy HQ; own HQ own turn loss; opponent destroys own HQ and enemy HQ not destroyed loss; both destroyed unresolved.

## `WEATHER_RULE_CONFLICT`

规则参考自相矛盾：`天气牌总数：27张` + 每个大方向9张 + special3，后文 `普通天气牌（27张）`. `websearch` 社区/Wiki 支持 27 + one per turn，未验证官网；官网已验证不可达。本地规则为准：`generate_weather_cards()` 生成 27 normal; `make_forecast_options` 2/4/6; special `蓝天/薄雾/狂风` no per-turn; normal one per turn. Not fabricated per-card effects.

## API

```python
from kards_engine import KardsEngine, Card, Effect, QQKardsAdapter, load_local_card_pool

eng = KardsEngine(seed=0)
eng.add_player("p1", nation="Britain")
eng.add_player("p2", nation="Germany")
# add Card list to player.deck; no invented card effects
eng.start_game(first_player="p1", shuffle=True, initial_draw=True)
# optional once at game start
eng.mulligan("p1", replace_indices=[0, 2])

eng.play_card("p1", hand_index=0, line="front", slot=0)
eng.move_unit("u1", line="front", slot=0)
eng.attack_unit("u1", target_id="u2")
eng.attack_hq("u1", hq_owner="p2")
eng.activate_counterorder("p2", 0)
eng.end_turn()
print(eng.to_json())
```

`Effect` fields `op/target/params/trigger/priority/order/explicit_order/condition`. Unknown `op` not silently applied; `engine.unapplied` records. `Card.effects`, `Card.counter_effects`, `counter_condition`, `veteran_face` must come from real card faces.

## QQ `kards_match` 集成

`C:\Users\Administrator\Documents\默认项目\data\plugins\kards_match` 现有 `@filter.command("kardsmatch")`, `td`, `cards`, `capture_message`, `kards_card_search`. 新引擎不强行改 `kards_match.main.py`. QQ 侧保证 `PYTHONPATH=C:\Users\Administrator\Documents\默认项目`。

```python
from kards_engine.qq_kards_adapter import QQKardsAdapter, KardsEngine

eng = KardsEngine(seed=0)
adapter = QQKardsAdapter(eng)
# inside kards_match handler:
# yield event.plain_result(adapter.status(event.get_sender_id() or ""))
# yield event.plain_result(adapter.snapshot_json())
```

现有 `kards_match` simplified 不自动执行完整 KARDS effects。要做完整 QQ KARDS，把 `kards_match` 的 `_load_state/_save_state` 存储替换为 `KardsEngine.snapshot()` / restore，或在 `capture_message` 外层调用本引擎；`event.plain_result(...)` 不截断；`watchmode` 可把纯文本渲染成图片，但本引擎不依赖。

## CLI

```powershell
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$env:PYTHONPATH='C:\Users\Administrator\Documents\默认项目'
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m kards_engine validate-rules
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m kards_engine demo --seed 0
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m kards_engine cards --query 155 --limit 1
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m kards_engine cards --query 155 --limit 0
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m kards_engine weather
```

## Verify

```powershell
& 'C:\Users\Administrator\Documents\默认项目\.venv\Scripts\python.exe' -m unittest discover -s 'C:\Users\Administrator\Documents\默认项目\kards_engine' -t 'C:\Users\Administrator\Documents\默认项目' -p 'test_kards_engine.py'
```
Expected `Ran 504 tests ... OK`（无 Pillow 的解释器下 `test_board_render.py` 的 3 个渲染测试自动 skip，其余全过；AstrBot 解释器下 504 个全跑）。

## 逐卡效果（`per_card_effects.py` / `per_card_effects_remaining.py`）

- 主文件 `BATCH_1..BATCH_166` 覆盖 current raw `CARD_INDEX=1..1665`（`BATCH_SIZE=10`）。
- 只写显式 `Effect`/`EffectOp`；`unknown->unapplied` 记进 `engine.unapplied`；`SKIPPED_BATCH_*` 保留原因，不静默成功。
- 依赖补已落地 10 张：`16th_rifles`(382)、`42nd_rifles`(388)、`17th_rifle_regiment`(449)（回合开始）、`845th_rifles`(397)（受伤→总部恢复）、`2nd_rifles`(383)/`45_mm_antitank_gun`(389)（对特定目标 +2 攻击）、`p40b_tomahawk`(434)（友方步兵部署光环）、`yak_9`(447)（亡计抽苏联牌）、`zhukov`(407)/`promotion`(835)（部署标记）。
- `mito_regiment`(317) 由 `per_card_effects_remaining.py` 的 `BATCH_32` 注册，主文件只加注释，不重复注册。
- 仍未实现（保持 SKIPPED）：位置条件、亡计抽牌变体、被动光环、天气触发、随机/抉择、counterorder 随机等。

## 本轮新增的显式 Effect 能力

- `EffectOp.ATTACK_BONUS_VS`：`params={"amount":2,"vs":"tank"|"infantry"|"artillery"|"fighter"|"bomber"|"blitz"|"闪击"|...}`，`trigger="attack"`，由 `attack_unit` 按目标是否命中加算；`target_matches_vs()` 判定。
- `EffectOp.MARK_CARD_DEPLOY_BUFF`：`params={"nation"/"card_type"/"is_unit" 过滤, "count":1, "attack":1, "defense":1, "abilities":["闪击"]}`，从本地卡池抽牌入手中并打标记，`play_card` 建单位时消费（`Player.card_marks`）。牌池范围是本地卡池，现役卡池过滤是引擎级 TODO。
- `EffectOp.HEAL_HQ`：新增 `params={"amount_from":"context_damage_amount"}`，取本次事件伤害量（`damage_received` 的 `context["amount"]`）。
- 触发 `friendly_deploy`：`play_card` 建单位后对场上其他友方单位逐个广播，`source=光环单位`、`target=新部署单位`，配合 `condition={"target_type_in":["infantry"]}` 做光环。

## 战场棋盘图 / 手牌宽图（`board_render.py`）

QQ `kardsengine` 每次操作后自动渲染两张白底黑字图：

1. `data/plugin_data/kards_match/kardsengine_board.png`：回合/当前玩家/先手、双方总部 `HQ/max`、士气、指挥点、槽位、`卡组 N 张 / 手牌 N 张 / 弃牌 N 张`、明牌数量与名单、三条阵线上的单位（攻/防、受伤、被压制、失能、隐蔽、行动花费、词条）。
2. `data/plugin_data/kards_match/kardsengine_hand.png`：宽图，把当前玩家手牌逐张拼接；明牌显示牌面，牌背显示「牌背（未揭示）」。

调用方：`kards_match/main.py` 的 `kardsengine` 命令先 `handle_kardsengine(...)`，再 `kardsengine_images(...)`，用 `event.chain_result([Plain(...), Image.fromFileSystem(...), ...])` 一起发；渲染失败退回纯文本并附 `KARDS_ENGINE_IMAGE_FAILED`。`Pillow` 只在 AstrBot 解释器里有，缺 Pillow 时 `kardsengine_images` 返回 `[]`。

## 对局模式（`ktd`）

- 入口：`ktd [p1国家] [p2国家] [seed]`（`td` 同义；等价 `kardsmatch td`）。**进入后自动建局**：用预设国家/seed 直接 `new` 一局 kards_engine（卡组从 `bilikards` 的 `deck_cards.json` 读，`LOCAL_CARD_POOL`），并出「棋盘 + 手牌」两张图，回 `KTD_INSTR_TIP`。
- **进入后拦截该用户所有消息当短指令**（每条 <7 字符）：`n`=重开，`s`=status，`d`=抽1，`e`=end，`p<N>`=打出手牌N号，`a<N>`=单位`u<N>`攻击前线首个可攻击敌人，`m<N>`=单位`u<N>`移到前线，`j`=json，`h`=帮助，`q/exit/退出/结束/投降`=退出。实现方式参照 `bilikards` 的 diy 模式（`@filter.event_message_type` 拦截 + `event.should_call_llm(False)` 不进 LLM，`session_id` 隔离）。
- 手动指令 <7 字符是硬约束（`test_short_mapping` 断言）；非退出且 `len > 6` 的未知消息直接拒绝（`指令过长（N 字符，需 <7）`）。
- 每次短指令自动出「战场棋盘 + 手牌宽图」两张图；`h` 只回文本帮助。
- `ktd <p1国家> <p2国家> <seed>` 会把国家/seed 存进对局预设，`n` 用它重开；退出后对局状态置 `ended` 不再拦截。

## Not included / risks

- no complete official 1646-card effect parser; `description` raw; `Effect` not auto-generated.
- no full `kards_match` rewrite. QQ 链路已在真实 AstrBot 解释器（`%APPDATA%\uv\tools\astrbot\Scripts\python.exe`，自带 `aiohttp 3.14.5` + `Pillow 13.0.0`）下验证：插件包 import（`@register`/`@llm_tool`/`filter` 全部执行）、`handle_kardsengine` 的 new/play/end、棋盘图与手牌宽图落盘、`opencode_bridge` 队列 pending-only 持久化与重启恢复。未连真实 QQ 账号跑 live 会话。
- 项目 `.venv` 只有引擎测试依赖，没有 `Pillow`/`aiohttp`/`astrbot`；渲染与 QQ 相关代码在无 Pillow 的解释器下自动降级（`kardsengine_images` 返回空列表，`test_board_render.py` skip）。
- no official website verification; `websearch` not official proof.
- no `MAX_COPIES` guess when rarity missing; no line capacity guess; `line_capacity=None`.
- `max_copies` only enforced if supplied by card/rarity.
- `retreat`, `inhibit`, `veteran`, `forecast`, `counterorder` edge cases need runtime validation.
- `SPECIAL_WEATHER_NAMES` includes aliases; exact per-card effects not fabricated.
- no deletion; no source modification to `kards_match` or `bilikards`.

