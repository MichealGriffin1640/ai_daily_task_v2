# iCloud Calendar 配置

# iCloud 账号配置
ICLOUD_USERNAME = "xxxxxxxx"  # 你自己的 iCloud 邮箱（Apple ID）
ICLOUD_PASSWORD = "xxxxxxxx"  # 你自己的应用专用密码（App-Specific Password）

# CalDAV 日历 URL
# 格式: https://caldav.icloud.com/<calendar-id>/
# 例如: https://caldav.icloud.com/12345678/calendars/home/
ICLOUD_CALENDAR_URL = "https://caldav.icloud.com/xxxxxxxx/calendars/home/"  # 你自己的 CalDAV 日历 URL

# 使用哪种同步方式
SYNC_METHOD = "ical"  # "ical" 或 "icloud"
# ical: 使用 GitHub Gist（当前方式，5分钟延迟）
# icloud: 使用 iCloud CalDAV（实时同步）
