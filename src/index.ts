#!/usr/bin/env node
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

      process.stdout.write(chalk.bold.green('\n=== SKILL RECOMMENDATIONS ===\n\n'));
      
      recommendations.forEach((rec, index) => {
        process.stdout.write(chalk.bold(`${index + 1}. ${rec.skillName}\n`));
        process.stdout.write(`   Skill ID: ${rec.skillId}\n`);
        process.stdout.write(`   Confidence: ${rec.confidence}/100\n`);
        process.stdout.write(`   Evidence: ${rec.evidence.length} sources\n\n`);
      });

      process.stdout.write(chalk.bold.blue('\n=== ANALYSIS SUMMARY ===\n\n'));
      process.stdout.write(`Repositories Scanned: ${repos.length}\n`);
      process.stdout.write(`API Calls: ${githubClient.getApiCallCount()}\n`);
      process.stdout.write(`Elapsed Time: ${elapsedTime}ms\n`);
      process.stdout.write(`Skills Recommended: ${recommendations.length}\n\n`);

    } catch (error: unknown) {
      if (error instanceof Error) {
        logger.error('Analysis failed', error);
      }
      process.exit(1);
    }
  });

program.parse();
