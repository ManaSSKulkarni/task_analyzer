### Smart Task Analyzer 🧠

 - A web application to manage, analyze, and prioritize tasks using multiple strategies and visualize them with an Eisenhower Matrix.


## Table of Contents

    1. Setup Instructions

    2. Algorithm Explanation

    3. Design Decisions

    4. Time Breakdown

    5. Optional Features

    6. Future Improvements



## Setup Instructions

    Follow these steps to set up and run the application locally:

        - Clone the repository:

            git clone <your-repo-url>
            cd <your-project-folder>

        - Create a virtual environment :

            python -m venv venv


        - Activate the virtual environment:

            Windows:

                venv\Scripts\activate

            Linux/Mac:

                source venv/bin/activate

        - Install dependencies:

            pip install -r requirements.txt


        - Apply migrations:

            python manage.py migrate


        - Run the development server:

            python manage.py runserver


        - Open the app in a browser at:

            http://127.0.0.1:8000/


## Algorithm Explanation

    The Smart Task Analyzer scores tasks based on multiple attributes to prioritize effectively. Each task is assigned a numerical score using a combination of importance, urgency, effort, and dependency factors:

        1. Importance – The criticality of the task on a scale from 1–10.

        2. Urgency – Calculated based on the due date relative to the current date. Tasks with imminent deadlines get higher urgency.

        3. Effort – Estimated time required to complete a task. Lower effort tasks get a slight priority boost for “quick wins.”

        4. Dependency – Tasks blocked by other tasks are deprioritized until dependencies are completed.

    These factors are normalized to a 0–1 scale. The final score combines them using weighted strategies. Four scoring strategies are implemented:

        1. Smart Balance: Balances urgency, importance, and effort. Suitable for day-to-day prioritization.

        2. Fastest Wins: Favors tasks with low estimated hours, allowing quick completion.

        3. High Impact: Prioritizes high-importance tasks regardless of urgency or effort.

        4. Deadline Driven: Focuses on tasks with the nearest deadlines first.

    Additionally, an Eisenhower Matrix visualizes tasks in four quadrants:

        I. Q1 (Urgent & Important) – Immediate attention required.

        II. Q2 (Urgent & Not Important) – Delegate if possible.

        III. Q3 (Not Urgent & Important) – Plan and schedule.

        IV. Q4 (Not Urgent & Not Important) – Optional/low-priority tasks.

    Circular dependencies between tasks are detected to prevent scheduling conflicts. This ensures that the suggested priorities are actionable and realistic.


## Design Decisions

    Frontend: Chose HTML + JavaScript + CSS for simplicity and flexibility. Tailored the UI for clarity in task visualization.

    Backend: Django + Django REST Framework ensures fast development and clean API endpoints.

    Matrix UI: Used CSS grid and flexbox to display quadrants clearly, allowing tasks to wrap neatly in each quadrant.

    Data Handling: Chose JSON-based bulk import to allow easy task entry, reducing friction for users.

## Trade-offs:

    Used random placement initially for tasks in the matrix for simplicity; later switched to flexbox for better readability.

    Did not implement persistent user accounts to keep the project lightweight.

## Time Breakdown (Approximate)

Section	                         | Hours Spent

Frontend HTML/CSS & Layout	     | 2
JavaScript Interactivity	     | 7
Django Backend & API Endpoints	 | 5
Task Scoring Algorithm	         | 3
Eisenhower Matrix Visualization	 | 1
Testing & Debugging	             | 2

Total	20


## Optional Features

    Bulk JSON Import – ✅ Implemented

    Eisenhower Matrix – ✅ Implemented with color-coded quadrants and hover effects

    Multiple scoring strategies – ✅ Implemented

    Task dependencies & circular detection – ✅ Implemented


## Future Improvements

    Add user authentication and personal dashboards.

    Implement drag-and-drop tasks in the Eisenhower Matrix.

    Enable real-time collaborative task management.

    Integrate notifications for urgent tasks.

    Improve scoring algorithm with machine learning to predict priority based on historical user behavior.

    Mobile-responsive design and theme customization.