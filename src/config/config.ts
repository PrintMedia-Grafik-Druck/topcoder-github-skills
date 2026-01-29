import * as dotenv from 'dotenv';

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
