    async def list_templates(self, flow_id: str | None, template_name: str | None = None) -> list[SimHubTemplate]:
        """Run `list-templates` and return the templates (one per version). Raises SimHubCliError if the CLI fails."""
        args = ["list-templates"]
        if self._project_id:
            args += ["--project-id", self._project_id]
        if template_name:
            args += ["--template-name", template_name]

        self._login_flows.start(flow_id)
        try:
            data = await asyncio.to_thread(self._run_json_command, flow_id, "list-templates", args)
            templates = _parse_templates(data)
        except SimHubCliError as exc:
            self._login_flows.fail(flow_id, str(exc))
            raise
        self._login_flows.complete(flow_id)
        logger.info("Listed %d SimHub templates", len(templates))
        return templates
