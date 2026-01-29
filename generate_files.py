import os

files = {
    "src/types/skill.types.ts": '''export interface SkillRecommendation {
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
''',
    "src/types/topcoder.types.ts": '''export interface TopcoderSkill {
  id: string;
  name: string;
  externalId?: string;
}
''',
    "src/config/config.ts": '''import * as dotenv from 'dotenv';

dotenv.config();

export interface Config {
  githubToken: string;
  topcoderApiUrl: string;
}

function validateConfig(): Config {
  const githubToken = process.env.GITHUB_TOKEN;
  const topcoderApiUrl = process.env.TOPCODER_API_URL || 'https://api.topcoder-dev.com/v5';

  if (!githubToken || githubToken.trim() === '') {
    throw new Error('GITHUB_TOKEN environment variable is required');
  }

  return { githubToken, topcoderApiUrl };
}

export const config = validateConfig();
''',
    "src/utils/logger.ts": '''enum LogLevel {
  INFO = 'INFO',
  WARN = 'WARN',
  ERROR = 'ERROR',
  SUCCESS = 'SUCCESS'
}

class Logger {
  private context: string;

  constructor(context: string) {
    this.context = context;
  }

  info(message: string): void {
    process.stdout.write(`[${LogLevel.INFO}] [${this.context}] ${message}\\n`);
  }

  warn(message: string): void {
    process.stderr.write(`[${LogLevel.WARN}] [${this.context}] ${message}\\n`);
  }

  error(message: string, error?: Error): void {
    process.stderr.write(`[${LogLevel.ERROR}] [${this.context}] ${message}\\n`);
    if (error && error.stack) {
      process.stderr.write(error.stack + '\\n');
    }
  }

  success(message: string): void {
    process.stdout.write(`[${LogLevel.SUCCESS}] [${this.context}] ${message}\\n`);
  }
}

export function createLogger(context: string): Logger {
  return new Logger(context);
}
''',
    "src/clients/github-client.ts": '''import { Octokit } from '@octokit/rest';
import { createLogger } from '../utils/logger';

const logger = createLogger('GitHubClient');

interface Repository {
  owner: { login: string };
  name: string;
}

export class GitHubClient {
  private octokit: Octokit;
  private apiCallCount = 0;

  constructor(token: string) {
    this.octokit = new Octokit({
      auth: token,
      userAgent: 'topcoder-github-skills-cli'
    });
  }

  async getUserRepos(): Promise<Repository[]> {
    try {
      this.apiCallCount++;
      logger.info('Fetching user repositories...');
      
      const response = await this.octokit.repos.listForAuthenticatedUser({
        sort: 'updated',
        per_page: 100
      });
      
      logger.success(`Fetched ${response.data.length} repositories`);
      return response.data as Repository[];
    } catch (error: unknown) {
      if (error instanceof Error) {
        logger.error('Failed to fetch repositories', error);
      }
      throw error;
    }
  }

  async getRepoLanguages(owner: string, repo: string): Promise<Record<string, number>> {
    try {
      this.apiCallCount++;
      const response = await this.octokit.repos.listLanguages({ owner, repo });
      return response.data;
    } catch (error: unknown) {
      logger.warn(`Failed to fetch languages for ${owner}/${repo}`);
      return {};
    }
  }

  getApiCallCount(): number {
    return this.apiCallCount;
  }
}
''',
    "src/clients/topcoder-client.ts": '''import axios, { AxiosInstance, AxiosError } from 'axios';
import { createLogger } from '../utils/logger';
import { config } from '../config/config';
import { TopcoderSkill } from '../types/topcoder.types';

const logger = createLogger('TopcoderClient');

export class TopcoderClient {
  private client: AxiosInstance;
  private skillsCache: TopcoderSkill[] | null = null;

  constructor() {
    this.client = axios.create({
      baseURL: config.topcoderApiUrl,
      timeout: 10000,
      headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json'
      }
    });
  }

  async getAllSkills(): Promise<TopcoderSkill[]> {
    if (this.skillsCache) {
      return this.skillsCache;
    }

    try {
      logger.info('Fetching skills from Topcoder API...');
      const response = await this.client.get<TopcoderSkill[]>('/standardized-skills');
      
      this.skillsCache = response.data;
      logger.success(`Loaded ${this.skillsCache.length} skills`);
      
      return this.skillsCache;
    } catch (error: unknown) {
      if (axios.isAxiosError(error)) {
        const axiosError = error as AxiosError;
        logger.error(`API Error: ${axiosError.message}`, axiosError);
      }
      throw new Error('Failed to fetch Topcoder skills');
    }
  }

  async findSkillByName(name: string): Promise<TopcoderSkill | null> {
    const skills = await this.getAllSkills();
    const normalized = name.toLowerCase();
    
    return skills.find(skill => 
      skill.name.toLowerCase() === normalized ||
      skill.name.toLowerCase().includes(normalized)
    ) || null;
  }
}
''',
    "src/analyzers/skill-matcher.ts": '''import { TopcoderClient } from '../clients/topcoder-client';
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
''',
    "src/index.ts": '''#!/usr/bin/env node
import { Command } from 'commander';
import { GitHubClient } from './clients/github-client';
import { TopcoderClient } from './clients/topcoder-client';
import { SkillMatcher } from './analyzers/skill-matcher';
import { createLogger } from './utils/logger';
import { config } from './config/config';
import chalk from 'chalk';

const logger = createLogger('CLI');

const program = new Command();

program
  .name('github-skills-analyzer')
  .description('Analyze GitHub profile and recommend Topcoder skills')
  .version('1.0.0');

program
  .command('analyze')
  .description('Analyze authenticated user GitHub profile')
  .action(async (): Promise<void> => {
    const startTime = Date.now();
    
    try {
      logger.info('Initializing...');
      
      const githubClient = new GitHubClient(config.githubToken);
      const topcoderClient = new TopcoderClient();
      const skillMatcher = new SkillMatcher(topcoderClient);

      logger.info('Fetching repositories...');
      const repos = await githubClient.getUserRepos();
      
      logger.info('Analyzing languages...');
      const languageStats = new Map<string, number>();
      
      for (const repo of repos) {
        const languages = await githubClient.getRepoLanguages(repo.owner.login, repo.name);
        
        for (const [lang, bytes] of Object.entries(languages)) {
          languageStats.set(lang, (languageStats.get(lang) || 0) + bytes);
        }
      }

      const recommendations = await skillMatcher.matchSkills(languageStats, repos.length);
      const elapsedTime = Date.now() - startTime;

      process.stdout.write(chalk.bold.green('\\n=== SKILL RECOMMENDATIONS ===\\n\\n'));
      
      recommendations.forEach((rec, index) => {
        process.stdout.write(chalk.bold(`${index + 1}. ${rec.skillName}\\n`));
        process.stdout.write(`   Skill ID: ${rec.skillId}\\n`);
        process.stdout.write(`   Confidence: ${rec.confidence}/100\\n`);
        process.stdout.write(`   Evidence: ${rec.evidence.length} sources\\n\\n`);
      });

      process.stdout.write(chalk.bold.blue('\\n=== ANALYSIS SUMMARY ===\\n\\n'));
      process.stdout.write(`Repositories Scanned: ${repos.length}\\n`);
      process.stdout.write(`API Calls: ${githubClient.getApiCallCount()}\\n`);
      process.stdout.write(`Elapsed Time: ${elapsedTime}ms\\n`);
      process.stdout.write(`Skills Recommended: ${recommendations.length}\\n\\n`);

    } catch (error: unknown) {
      if (error instanceof Error) {
        logger.error('Analysis failed', error);
      }
      process.exit(1);
    }
  });

program.parse();
'''
}

for filepath, content in files.items():
    dirpath = os.path.dirname(filepath)
    if dirpath:
        os.makedirs(dirpath, exist_ok=True)
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Created: {filepath}")

print("\nAll files generated successfully!")
