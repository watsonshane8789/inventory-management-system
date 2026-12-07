    async def list_templates(self, flow_id: str | None, template_name: str | None = None) -> list[SimHubTemplate]:
        logger.debug("Mock testbench list templates, no SimHub call made, templateName=%s", template_name)
        templates = [
            SimHubTemplate(id="mock-template-gatt-1", name="GATT", version="0.0.1"),
            SimHubTemplate(id="mock-template-dev-1", name="GATT_Windows_only_no_gpu_dev", version="1.0.1"),
            SimHubTemplate(id="mock-template-dev-2", name="GATT_Windows_only_no_gpu_dev", version="2.0.0"),
        ]
        return [t for t in templates if template_name is None or t.name == template_name]
