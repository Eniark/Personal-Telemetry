import requests
import datetime

from telemetry_shared.enums import ClassificationRole

class TelemetryAPIClient:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def get_trend(self, table_name: str, frequency: str, start_date: str, end_date: str):
        response = requests.get(
            f"{self.base_url}/trend",
            params={"table": table_name, "frequency": frequency, "start_date": start_date, "end_date": end_date},
            timeout=5
        )
        response.raise_for_status()
        return response.json()

    def get_event_distribution(self, table_name: str, period: str):
        response = requests.get(
            f"{self.base_url}/distribution",
            params={"table": table_name, "period": period},
            timeout=5
        )
        response.raise_for_status()
        return response.json()


    def update_classification(self, event_id: str, classification: str) -> None:
        requests.put(
            url="http://localhost:8000/classify_event",
            json={
                "event_id": event_id,
                "type": self.TABLE_NAME,
                "classification": {
                    "class_":classification,
                    "classified_at": datetime.datetime.now().isoformat(),
                    "classified_by": ClassificationRole.USER.value,
                    "confidence": 100,
                }
            },
            timeout=5
        )

        # self.repository.update_classification(row_id=event_id, classification=classification, table=self.TABLE_NAME)
    
    def get_events(self, table: str, params: tuple = ()) -> list[dict]:
        response = requests.get(
            f"http://{self.base_url}/events",
            params={"table": table, "params": params},
            timeout=5
        )
        response.raise_for_status()
        return response.json()