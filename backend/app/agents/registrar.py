from datetime import timedelta

from temporalio import activity, workflow


# Define Activity
@activity.defn
async def check_seat_availability(course_id: str) -> str:
    """Activity to check seat availability for a course.
    In a real scenario, this would scrape NYU Albert or query the DB.
    """
    # For prototype, we'll import the scraper or just mock it to avoid heavy scraping
    # We'll use the DB to check latest status if available, or just mock status change

    # Mock Logic for Demo:
    # If minute is even -> Open, else Closed
    import datetime

    now = datetime.datetime.now()
    status = "Open" if now.minute % 2 == 0 else "Closed"

    activity.logger.info(f"Checking seat for {course_id}: {status}")
    return status


@activity.defn
async def send_alert(email: str, course_id: str, status: str) -> str:
    """Activity to send an alert (mock email)."""
    activity.logger.info(f"ALERT: Course {course_id} is now {status}! Emailed {email}")
    return f"Email sent to {email}"


# Define Workflow
@workflow.defn
class MonitorCourseWorkflow:
    @workflow.run
    async def run(self, course_id: str, email: str):
        workflow.logger.info(f"Started monitoring {course_id} for {email}")

        last_status = "Closed"  # Assume start as closed or unknown

        while True:
            # Execute activity to check status
            status = await workflow.execute_activity(
                check_seat_availability, course_id, start_to_close_timeout=timedelta(seconds=10)
            )

            # Logic: If status changes to Open, alert!
            if status == "Open" and last_status != "Open":
                await workflow.execute_activity(
                    send_alert,
                    args=[email, course_id, status],
                    start_to_close_timeout=timedelta(seconds=5),
                )
                # Maybe stop after alerting? or keep monitoring?
                # For "One Shot" notification, return.
                return "Course Opened!"

            last_status = status

            # Sleep for 60 seconds before next check
            await workflow.sleep(timedelta(seconds=60))
