export type Language = "en" | "mr";
export type ThemeMode = "light" | "dark";
export type SortOption = "featured" | "name" | "rating";

export interface Category {
  id: number;
  name_en: string;
  name_mr: string;
  slug: string;
  icon: string;
  display_order: number;
  destination_count: number;
}

export interface Taluka {
  id: number;
  district_id: number;
  name_en: string;
  name_mr?: string | null;
  slug: string;
  latitude?: number | null;
  longitude?: number | null;
  source_url?: string | null;
  has_verified_boundary: boolean;
  destination_count: number;
}

export interface DistrictSummary {
  id: number;
  name_en: string;
  name_mr: string;
  slug: string;
  aliases: string[];
  division?: string | null;
  description?: string | null;
  description_mr?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  image_url?: string | null;
  has_verified_taluka_map: boolean;
  taluka_data_note?: string | null;
  destination_count: number;
  taluka_count: number;
}

export interface DistrictDetail extends DistrictSummary {
  source_url?: string | null;
  talukas: Taluka[];
}

export interface DestinationRef {
  id: number;
  name_en: string;
  name_mr?: string | null;
  slug: string;
}

export interface DestinationCard {
  id: number;
  name_en: string;
  name_mr?: string | null;
  slug: string;
  alternate_names?: string | null;
  description_en: string;
  description_mr?: string | null;
  latitude: number;
  longitude: number;
  coordinates_verified: boolean;
  image_url?: string | null;
  image_attribution?: string | null;
  image_license?: string | null;
  is_featured: boolean;
  is_hidden_gem: boolean;
  district: DestinationRef;
  taluka?: DestinationRef | null;
  category: DestinationRef;
  average_rating?: number | null;
  review_count: number;
}

export interface DestinationImage {
  id: number;
  image_url: string;
  caption_en?: string | null;
  caption_mr?: string | null;
  attribution?: string | null;
  license?: string | null;
  source_url?: string | null;
  display_order: number;
}

export interface NearbyDestination {
  id: number;
  name_en: string;
  name_mr?: string | null;
  slug: string;
  category_name_en: string;
  category_name_mr: string;
  district_name_en: string;
  latitude: number;
  longitude: number;
  distance_km: number;
  image_url?: string | null;
}

export interface DestinationDetail extends DestinationCard {
  entry_fee?: string | null;
  opening_time?: string | null;
  closing_time?: string | null;
  best_time_to_visit?: string | null;
  travel_information?: string | null;
  historical_information?: string | null;
  historical_information_mr?: string | null;
  accessibility_information?: string | null;
  source_url?: string | null;
  source_name?: string | null;
  last_verified_at?: string | null;
  created_at: string;
  updated_at: string;
  images: DestinationImage[];
  nearby_destinations: NearbyDestination[];
}

export interface DestinationListResponse {
  items: DestinationCard[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_ratings: boolean;
}

export interface GlobalSearchResponse {
  query: string;
  districts: Array<{
    id: number;
    name_en: string;
    name_mr: string;
    slug: string;
    destination_count: number;
  }>;
  talukas: Array<{
    id: number;
    name_en: string;
    name_mr?: string | null;
    slug: string;
    district_id: number;
    district_name_en: string;
    district_slug: string;
  }>;
  categories: Array<{
    id: number;
    name_en: string;
    name_mr: string;
    slug: string;
    icon: string;
  }>;
  destinations: Array<{
    id: number;
    name_en: string;
    name_mr?: string | null;
    slug: string;
    district_id: number;
    district_name_en: string;
    district_slug: string;
    taluka_id?: number | null;
    taluka_name_en?: string | null;
    taluka_slug?: string | null;
    category_name_en: string;
    category_slug: string;
  }>;
}

export interface GeoJsonFeature {
  type: "Feature";
  geometry: {
    type: "Polygon" | "MultiPolygon";
    coordinates: unknown;
  };
  properties: Record<string, unknown>;
}

export interface MaharashtraGeoJsonResponse {
  type: "FeatureCollection";
  metadata?: Record<string, unknown>;
  features: GeoJsonFeature[];
}

export interface DistrictTalukaGeoJsonResponse {
  type: "FeatureCollection";
  available: boolean;
  metadata?: Record<string, unknown>;
  district: {
    id: number;
    slug: string;
    name_en: string;
    name_mr: string;
    has_verified_taluka_map: boolean;
    taluka_data_note?: string | null;
  };
  talukas: Taluka[];
  features: GeoJsonFeature[];
}

export interface UserProfile {
  id: number;
  name: string;
  email: string;
  role: "user" | "admin";
  preferred_language: Language;
  created_at: string;
}

export interface FavouriteItem {
  id: number;
  destination_id: number;
  created_at: string;
  destination: DestinationCard;
}

export interface ReviewItem {
  id: number;
  user_id: number;
  user_name: string;
  destination_id: number;
  destination_name_en?: string | null;
  rating: number;
  comment?: string | null;
  status: "published" | "hidden" | "flagged";
  created_at: string;
  updated_at: string;
}

export interface TripDestinationItem {
  id: number;
  destination_id: number;
  visit_order: number;
  notes?: string | null;
  destination: DestinationCard;
}

export interface TripItem {
  id: number;
  user_id: number;
  trip_name: string;
  notes?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  created_at: string;
  updated_at: string;
  destinations: TripDestinationItem[];
}

export interface DistrictCoverageItem {
  district_id: number;
  name_en: string;
  name_mr: string;
  slug: string;
  has_verified_taluka_map: boolean;
  taluka_data_note?: string | null;
  taluka_count: number;
  talukas_with_boundaries: number;
  destination_count: number;
  talukas_with_destinations: number;
}

export interface CoverageReport {
  total_districts: number;
  districts_with_taluka_maps: number;
  total_talukas: number;
  talukas_with_boundaries: number;
  total_destinations: number;
  verified_destinations: number;
  featured_destinations: number;
  hidden_gems: number;
  districts: DistrictCoverageItem[];
}
