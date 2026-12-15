/**
 * Test cases:
 * 1. listProjects requests /projects and returns the list.
 * 2. selectProject posts the project name to /auth/project.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { listProjects, selectProject } from '../../src/api/projects';
import { apiGet, apiPost } from '../../src/api/http_client';

vi.mock('../../src/api/http_client', () => ({
    apiGet: vi.fn(),
    apiPost: vi.fn(),
}));

describe('projects api', () => {
    beforeEach(() => {
        vi.resetAllMocks();
    });

    it('should request and return the projects', async () => {
        const projects = [{ name: 'ADAS' }];
        vi.mocked(apiGet).mockResolvedValue(projects);

        await expect(listProjects()).resolves.toBe(projects);
        expect(apiGet).toHaveBeenCalledWith('/projects');
    });

    it('should post the selected project name', async () => {
        await selectProject('ADAS');

        expect(apiPost).toHaveBeenCalledWith('/auth/project', { projectName: 'ADAS' });
    });
});
