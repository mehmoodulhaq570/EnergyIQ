import type { components } from "./api-types";

type S = components["schemas"];

export type Location = S["Location"];
export type Appliance = S["Appliance"];
export type Disco = S["Disco"];
export type EnergyProfileInput = S["EnergyProfileInput"];
export type ApplianceUsage = S["ApplianceUsage"];
export type MonthlyReading = S["MonthlyReading"];
export type SolarPreferences = S["SolarPreferences"];
export type AnalysisRequest = S["AnalysisRequest-Input"];
export type AnalysisResponse = S["AnalysisResponse"];
export type AnalysisSummary = S["AnalysisSummary"];
export type AdvisorContext = S["AdvisorContext"];
export type AdvisorChatResponse = S["AdvisorChatResponse"];
export type HealthResponse = S["HealthResponse"];
export type Recommendation = S["SolarRecommendationResponse"];
export type PropertyType = S["PropertyType"];
export type InputMode = S["InputMode"];
export type Goal = NonNullable<SolarPreferences["goal"]>;
export type MeteringMode = NonNullable<SolarPreferences["metering_mode"]>;
export type SolarCandidate = S["SolarCandidate"];
export type MonthlySolarDetail = S["MonthlySolarDetail"];
export type ApplianceConsumption = S["ApplianceConsumption"];
