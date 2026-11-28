import json
from pathlib import Path

path = Path(r"C:\Users\Administrator\Documents\默认项目\data\cmd_config.json")
text = path.read_text(encoding="utf-8-sig")
cfg = json.loads(text)

MODEL_ID = "openai-responses/deepseek-v4.1-flash-1017"
providers = cfg.get("provider") or []
if not any(item.get("id") == MODEL_ID for item in providers):
    providers.append(
        {
            "id": MODEL_ID,
            "enable": True,
            "provider_source_id": "openai-responses",
            "model": "deepseek-v4.1-flash-1017",
            "modalities": ["text", "image", "tool_use"],
            "custom_extra_body": {},
            "max_context_tokens": 1048576,
        }
    )
cfg["provider"] = providers
cfg.setdefault("provider_settings", {})["default_image_caption_provider_id"] = MODEL_ID

path.write_text(
    json.dumps(cfg, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8-sig",
)
print("provider added:", any(item.get("id") == MODEL_ID for item in providers))
print("default:", cfg["provider_settings"]["default_image_caption_provider_id"])
