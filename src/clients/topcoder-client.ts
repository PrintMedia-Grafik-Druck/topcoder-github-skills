import axios, { AxiosInstance, AxiosError } from 'axios';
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
