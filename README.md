# WorkLock Pro

WorkLock Pro is a modern Windows productivity and digital discipline application built with Python and CustomTkinter.

The application helps users control computer access based on a predefined schedule, encouraging healthier work habits, reducing distractions, and improving productivity.

## Features

### Time-Based Access Control

* Define allowed usage hours.
* Automatically lock the device outside the allowed schedule.
* Support for daily recurring schedules.

### Full-Screen Lock Mode

* Modern lock screen interface.
* Countdown until the next unlock period.
* Always-on-top lock overlay.
* Emergency unlock option.

### Productivity Dashboard

* Daily usage statistics.
* Weekly and monthly activity tracking.
* Session monitoring.
* Schedule overview.

### Security Features

* Password-protected settings.
* Activity and security logs.
* Time manipulation detection.
* Unauthorized access monitoring.

### Notifications

* Lock warnings before scheduled lock time.
* Unlock notifications.
* Background monitoring service.

### Modern UI

* Built with CustomTkinter.
* Dark and Light themes.
* Clean Windows 11-inspired design.
* Responsive dashboard and settings pages.

## Technology Stack

* Python 3.12+
* CustomTkinter
* SQLite
* APScheduler
* psutil
* pywin32
* cryptography
* Pillow

## Project Structure

```text
WorkLockPro/
│
├── analytics/
├── database/
├── lockscreen/
├── notifications/
├── security/
├── services/
├── ui/
├── utils/
│
├── main.py
├── requirements.txt
└── README.md
```

## Screens

* Dashboard
* Schedule Management
* Statistics
* Security Center
* Activity Logs
* Settings
* Lock Screen

## Goals

WorkLock Pro was created to help users:

* Maintain a healthy work-life balance.
* Reduce late-night computer usage.
* Improve focus and productivity.
* Build stronger digital discipline habits.

## Installation

```bash
git clone https://github.com/yourusername/WorkLockPro.git

cd WorkLockPro

pip install -r requirements.txt

python main.py
```

## License

This project is licensed under the MIT License.

## Author

Developed by Abdo.
