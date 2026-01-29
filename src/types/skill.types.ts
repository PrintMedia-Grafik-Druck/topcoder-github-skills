export interface SkillRecommendation {
  skillId: string;
  skillName: string;
  confidence: number;
  evidence: Evidence[];
}

export interface Evidence {
  type: 'repository' | 'commit' | 'language';
  url: string;
  description: string;
  weight: number;
}

export interface AnalysisSummary {
  repositoriesScanned: number;
  commitsAnalyzed: number;
  apiCallsTotal: number;
  elapsedTimeMs: number;
  recommendations: SkillRecommendation[];
}
