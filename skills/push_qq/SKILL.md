# push_qq Skill

## 触发条件
当需要向用户推送QQ消息时触发

## 使用方法
```bash
python skills/push_qq/main.py --user_id "123456" --message "消息内容"
```

## 参数
- user_id: QQ用户ID（必需）
- message: 消息内容（必需）
- image_url: 图片URL（可选）

## 返回
JSON格式，包含success和message字段
