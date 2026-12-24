export interface AnalyticsSummary {
  spent_today: number;
  spent_month: number;
  total_expenses: number;
}

export interface AnalyticsTrend {
  dates: string[];
  amounts: number[];
}

export interface AnalyticsCategory {
  category: string;
  amount: number;
}

export interface AnalyticsCalendar {
  date: string;
  amount: number;
}

export interface TopMenu {
  name: string;
  restaurant: string;
  count: number;
  total: number;
}

export interface TopRestaurant {
  id: number;
  name: string;
  count: number;
  total: number;
}

export interface AnalyticsInsights {
  top_menus: TopMenu[];
  top_restaurants: TopRestaurant[];
  current_month_total: number;
  previous_month_total: number;
  mom_change_percent: number | null;
}

