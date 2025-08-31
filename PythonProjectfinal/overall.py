from kivy.app import App
from kivy.uix.screenmanager import Screen
from kivy.properties import NumericProperty, StringProperty
from kivy.clock import Clock
from kivy.metrics import dp
import threading


class OverallScreen(Screen):
    # Properties for values
    home_value = NumericProperty(0.0)
    travel_value = NumericProperty(0.0)
    food_value = NumericProperty(0.0)
    others_value = NumericProperty(0.0)
    overall_value = NumericProperty(0.0)
    impact_text = StringProperty("")

    # Progress bar widths
    home_progress = NumericProperty(0)
    travel_progress = NumericProperty(0)
    food_progress = NumericProperty(0)
    others_progress = NumericProperty(0)

    # Constants
    BAR_MAX_WIDTH = 250  # Max width for progress bars in pixels
    MAX_BAR_VALUE = 2  # Fixed max value for progress bars (tons)

    def on_pre_enter(self, *args):
        """Called before the screen is shown"""
        self.home_value = 0.0
        self.travel_value = 0.0
        self.food_value = 0.0
        self.others_value = 0.0
        self.categories_loaded = 0
        self.fetch_footprint_data()

    def fetch_footprint_data(self):
        """Fetch footprint data from Firebase in a background thread"""
        threading.Thread(target=self._fetch_data_thread).start()

    def _fetch_data_thread(self):
        """Thread function to fetch data without blocking UI"""
        app = App.get_running_app()
        auth = app.auth
        db = app.db

        user = auth.current_user
        if not user:
            print("User not authenticated")
            return

        user_id = user['localId']

        # Fetch each category separately
        self.fetch_category_data(db, user_id, "home")
        self.fetch_category_data(db, user_id, "travel")
        self.fetch_category_data(db, user_id, "food")
        self.fetch_category_data(db, user_id, "others")

    def fetch_category_data(self, db, user_id, category_name):
        """Fetch data for a specific category from the correct path"""
        try:
            # Correct path: users/{user_id}/surveys/{category_name}
            ref = db.child("users").child(user_id).child("surveys").child(category_name)
            snapshot = ref.get()

            if snapshot.val() is None:
                print(f"No data for {category_name}")
                self.process_category_data(None, category_name)
                return

            self.process_category_data(snapshot.val(), category_name)
        except Exception as e:
            print(f"Error fetching {category_name}: {str(e)}")
            self.process_category_data(None, category_name)

    def process_category_data(self, data, category_name):
        """Process the data for a category"""
        footprint = 0.0

        if data:
            # Extract footprint value based on category
            if category_name == "home" and "annual_emissions" in data:
                footprint = data["annual_emissions"]
            elif category_name == "travel" and "annual_emissions" in data:
                footprint = data["annual_emissions"]
            elif category_name == "food" and "annual_emissions" in data:
                footprint = data["annual_emissions"]
            elif category_name == "others" and "annual_emissions" in data:
                footprint = data["annual_emissions"]
            # Fallback to other possible keys
            elif "footprint" in data:
                footprint = data["footprint"]
            elif "carbon_footprint" in data:
                footprint = data["carbon_footprint"]
            elif "home_footprint" in data:
                footprint = data["home_footprint"]

        Clock.schedule_once(lambda dt: self._update_category_value(category_name, footprint))

    def _update_category_value(self, category_name, value):
        if category_name == "home":
            self.home_value = value
        elif category_name == "travel":
            self.travel_value = value
        elif category_name == "food":
            self.food_value = value
        elif category_name == "others":
            self.others_value = value

        self.categories_loaded += 1

        if self.categories_loaded == 4:
            self.update_total_and_ui()

    def update_total_and_ui(self):
        total = self.home_value + self.travel_value + self.food_value + self.others_value
        self.overall_value = total
        self.impact_text = self.get_impact_description(total)

        # Calculate progress widths based on fixed MAX_BAR_VALUE
        self.update_progress_bars()

    def get_impact_description(self, total_tons):
        if total_tons <= 0:
            return "Complete surveys to calculate your carbon impact"

        billboards = self.calculate_billboards(total_tons)
        return f"{total_tons:.1f} tons of CO2e would melt an area of arctic sea ice the size of {billboards} {'billboard' if billboards == 1 else 'billboards'}"

    def calculate_billboards(self, total_tons):
        if total_tons <= 0:
            return 0

        square_meters = total_tons * 3
        billboards = max(1, int(square_meters / 18))
        return billboards

    def update_progress_bars(self):
        """Update progress bar widths based on fixed MAX_BAR_VALUE"""
        # Calculate progress widths using fixed MAX_BAR_VALUE
        self.home_progress = min(self.BAR_MAX_WIDTH,
                                 max(dp(5), (self.home_value / self.MAX_BAR_VALUE) * self.BAR_MAX_WIDTH))

        self.travel_progress = min(self.BAR_MAX_WIDTH,
                                   max(dp(5), (self.travel_value / self.MAX_BAR_VALUE) * self.BAR_MAX_WIDTH))

        self.food_progress = min(self.BAR_MAX_WIDTH,
                                 max(dp(5), (self.food_value / self.MAX_BAR_VALUE) * self.BAR_MAX_WIDTH))

        self.others_progress = min(self.BAR_MAX_WIDTH,
                                   max(dp(5), (self.others_value / self.MAX_BAR_VALUE) * self.BAR_MAX_WIDTH))

    def update_survey(self):
        self.manager.current = 'takeservey'