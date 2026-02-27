# 🤖 Automation Overview: Knowledge-hub Hub

The **Knowledge-hub Hub** is designed as a **Level-6 Autonomous System**. This means it can run entirely without human intervention once configured, including self-monitoring and error recovery.

## 🏗️ The 4 Layers of Automation

### 1. The Autonomous Engine (`auto_updater.py`)
*   **Continuous Loop**: Operates in a `while True` loop, sleeping and waking up to scan for new content.
*   **Smart Discovery**: Uses a hierarchical crawler to "drill down" into nested categories (like Trimesters -> Weeks) before articles.
*   **AI Transformation**: Automatically converts raw HTML into structured, multi-lingual (English/Telugu) content using Gemini AI.

### 2. The Global Scheduler (`autonomous_scheduler.py`)
*   **Task Orchestration**: Manages the "long-term memory" of the system.
*   **Cycles**:
    *   **Hourly**: Triggers the Crawl Engine.
    *   **Weekly**: Runs the **Gap Detector** to find topics the system is missing.
    *   **10-Minutely**: Runs health checks.

### 3. The Self-Healing Supervisor (`supervisor.py`)
*   **Resource Monitoring**: Checks system RAM and API success rates every 5 minutes.
*   **Auto-scaling**: If it detects "429 Too Many Requests" from Gemini, it **automatically scales down** concurrency to prevent a crash.
*   **State Persistence**: Saves the "governance" of the system in `governance.json`.

### 4. Zero-Click Startup
*   **Enable_Auto_Startup.ps1**: A script that registers the automation as a Windows background task.
*   **Silent_Start.vbs**: Ensures the robot runs in the background without a command prompt window popping up.

---

## 👨‍💻 What is NOT Automated? (Manual Steps)

While the *operation* is 100% automated, the following still require human oversight:

1.  **Initial Configuration**: You must provide API keys (`.env`) and the starting URL.
2.  **Quality Safeguards**: If the AI is unsure about a medical fact (Quality Score < 75), it flags the article for **Manual Review** in the database rather than publishing it blindly.
3.  **Database Maintenance**: Major schema changes or security policy updates require a human developer.

> [!TIP]
> To see the automation in action, check `automation.log` or `scheduler.log`. These files track every "thought" and action the system takes.
