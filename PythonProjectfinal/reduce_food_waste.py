from kivy.uix.screenmanager import Screen
from kivy.properties import StringProperty, NumericProperty
from kivy.clock import Clock
from kivy.uix.popup import Popup
from kivy.uix.label import Label
from kivy.app import App
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
import json
import os


class ClickableFooterItem(ButtonBehavior, BoxLayout):
    pass


class ClickableBoxLayout(ButtonBehavior, BoxLayout):
    pass


class ReduceFoodWasteScreen(Screen):
    co2_saved = StringProperty("400g")
    tali_points = StringProperty("+25")
    progress_count = NumericProperty(0)   # goes 0–5
    habit_text = StringProperty("Track this 5 times to form a habit")
    card_id = None
    user_id = None
    _processing_click = False  # Flag to prevent multiple clicks

    def __init__(self, **kwargs):
        super(ReduceFoodWasteScreen, self).__init__(**kwargs)
        app = App.get_running_app()
        self.card_manager = app.card_manager
        self.load_data()

    def on_enter(self):
        """Called when the screen is displayed"""
        app = App.get_running_app()
        if hasattr(app, 'current_user') and app.current_user:
            self.user_id = app.current_user.get('uid')
            print(f"User ID set to: {self.user_id}")
        else:
            self.user_id = None
            print("Warning: No user logged in")

    def load_data(self):
        if os.path.exists("food_waste_data.json"):
            try:
                with open("food_waste_data.json", "r") as f:
                    data = json.load(f)
                    self.progress_count = data.get("progress_count", 0)
                    self.card_id = data.get("card_id", None)
                    print(f"Loaded data: progress_count={self.progress_count}, card_id={self.card_id}")
            except Exception as e:
                print(f"Error loading food waste data: {e}, starting fresh")
                self.progress_count = 0
                self.card_id = None
        else:
            print("No food waste data file found")

        self.update_ui()

    def save_data(self):
        data = {
            "progress_count": self.progress_count,
            "card_id": self.card_id
        }
        try:
            with open("food_waste_data.json", "w") as f:
                json.dump(data, f)
            print(f"Saved data: progress_count={self.progress_count}, card_id={self.card_id}")
        except Exception as e:
            print(f"Error saving data: {e}")

    def update_ui(self):
        remaining = 5 - self.progress_count
        if remaining > 0:
            self.habit_text = f"Track this {remaining} more times to form a habit"
        else:
            self.habit_text = "Habit formed! Great job!"

    def on_i_did_this(self):
        # Prevent multiple rapid clicks
        if self._processing_click:
            return

        self._processing_click = True
        try:
            print(f"on_i_did_this called. Current progress: {self.progress_count}")
            print(f"User ID: {self.user_id}")

            # Always update Firebase
            self.update_firebase_data()

            # Progress capped at 5
            if self.progress_count < 5:
                self.progress_count += 1

                if self.progress_count == 1 and self.card_id is None:
                    self.card_id = self.card_manager.create_card(
                        "Reduce Food Waste",
                        "400g",
                        "+25"
                    )
                    print(f"Created new card with ID: {self.card_id}")
                elif self.card_id is not None:
                    # Send progress count (1–5)
                    self.card_manager.update_card_progress(self.card_id, self.progress_count)
                    print(f"Updated card {self.card_id} progress count to {self.progress_count}")

                self.update_ui()
                self.save_data()
            else:
                print("Progress count at maximum (5), but Firebase updated")
        finally:
            self._processing_click = False

    def update_firebase_data(self):
        """Update Firebase with data at root level"""
        app = App.get_running_app()

        if not self.user_id:
            if hasattr(app, 'current_user') and app.current_user:
                self.user_id = app.current_user.get('uid')
                print(f"Retrieved user ID from app: {self.user_id}")
            else:
                print("Error: No user logged in")
                self.show_success("Please log in to save your progress")
                return

        if not hasattr(app, 'db') or app.db is None:
            print("Error: Firebase not initialized")
            self.show_success("Connection error. Data saved locally only.")
            return

        try:
            # Get current values from root level
            current_points = 0
            current_co2 = 0

            # Try to get current values
            points_data = app.db.child("taliPoints").get().val()
            co2_data = app.db.child("totalCO2Saved").get().val()

            if points_data is not None:
                current_points = int(points_data)
            if co2_data is not None:
                current_co2 = float(co2_data)

            # Calculate new values
            updated_points = current_points + 25
            updated_co2 = current_co2 + 0.4

            # Update values at root level
            app.db.child("taliPoints").set(updated_points)
            app.db.child("totalCO2Saved").set(updated_co2)

            print("Firebase updated successfully with root-level data")
            print(f"Previous values - Points: {current_points}, CO2: {current_co2}")
            print(f"New values - Points: {updated_points}, CO2: {updated_co2}")

            # Navigate to completion screen
            self.navigate_to_completion()

        except Exception as e:
            print(f"Error updating Firebase: {e}")
            import traceback
            traceback.print_exc()
            self.save_pending_update()
            self.show_success("Offline: Data will sync when connected")

    def save_pending_update(self):
        """Save update to be applied later when online"""
        try:
            pending_file = "pending_updates.json"
            updates = []

            if os.path.exists(pending_file):
                with open(pending_file, "r") as f:
                    updates = json.load(f)

            updates.append({
                "type": "root_update",
                "taliPoints": 25,
                "totalCO2Saved": 0.4,
                "timestamp": Clock.get_time()
            })

            with open(pending_file, "w") as f:
                json.dump(updates, f)

            print("Saved pending update for later sync")

        except Exception as e:
            print(f"Error saving pending update: {e}")

    def navigate_to_completion(self):
        # Navigate to the ReduceF_waste_Done screen
        app = App.get_running_app()
        app.root.current = 'reduce_food_waste_done'

    def reset_data(self):
        self.progress_count = 0
        self.card_id = None

        try:
            if os.path.exists("food_waste_data.json"):
                os.remove("food_waste_data.json")
                print("Deleted food_waste_data.json")
        except Exception as e:
            print(f"Error deleting food waste data: {e}")

        self.update_ui()
        self.show_success("Data has been reset successfully!")
        print("All data has been reset")

    # Navigation methods
    def navigate_to_progress(self):
        App.get_running_app().root.current = 'progress'

    def navigate_to_home(self):
        App.get_running_app().root.current = 'body'

    def navigate_to_search(self):
        App.get_running_app().root.current = 'search'

    def navigate_to_connect(self):
        App.get_running_app().root.current = 'connect'

    def navigate_to_rewards(self):
        App.get_running_app().root.current = 'reward'

    def show_success(self, message):
        popup = Popup(title='Success',
                      content=Label(text=message),
                      size_hint=(None, None),
                      size=(300, 150))
        popup.open()
        Clock.schedule_once(lambda dt: popup.dismiss(), 2)