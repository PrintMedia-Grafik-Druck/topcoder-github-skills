import { TopcoderClient } from '../clients/topcoder-client';
import { SkillRecommendation } from '../types/skill.types';
import { createLogger } from '../utils/logger';

const logger = createLogger('SkillMatcher');

const LANGUAGE_SKILL_MAP: Record<string, string[]> = {
  'TypeScript': ['TypeScript', 'JavaScript', 'Node.js'],
  'JavaScript': ['JavaScript', 'Node.js'],
  'Python': ['Python'],
  'Java': ['Java'],
  'Go': ['Go'],
  'Rust': ['Rust'],
  'C++': ['C++'],
  'C#': ['C#'],
  'Ruby': ['Ruby'],
  'PHP': ['PHP'],
  'Swift': ['Swift'],
  'Kotlin': ['Kotlin']
};

export class SkillMatcher {
  private topcoderClient: TopcoderClient;

  constructor(topcoderClient: TopcoderClient) {
    this.topcoderClient = topcoderClient;
  }

  async matchSkills(
    languageStats: Map<string, number>,
    repoCount: number
  ): Promise<SkillRecommendation[]> {
    const recommendations: SkillRecommendation[] = [];
    
    logger.info('Matching skills...');
    
    for (const [language, bytes] of languageStats.entries()) {
      const skillNames = LANGUAGE_SKILL_MAP[language] || [language];
      
      for (const skillName of skillNames) {
        const skill = await this.topcoderClient.findSkillByName(skillName);
        
        if (skill) {
          const confidence = this.calculateConfidence(bytes, repoCount);
          
          recommendations.push({
            skillId: skill.id,
            skillName: skill.name,
            confidence,
            evidence: [{
              type: 'language',
              url: '#',
              description: `${language} detected (${bytes} bytes)`,
              weight: confidence
            }]
          });
        }
      }
    }

    return recommendations.sort((a, b) => b.confidence - a.confidence);
  }

  private calculateConfidence(bytes: number, repoCount: number): number {
    const normalized = Math.min(bytes / 100000, 1);
    const repoBonus = Math.min(repoCount / 10, 0.5);
    
    return Math.min(Math.round((normalized * 50 + repoBonus * 50)), 100);
  }
}
