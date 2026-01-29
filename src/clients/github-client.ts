import { Octokit } from '@octokit/rest';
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
