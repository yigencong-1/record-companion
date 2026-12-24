return {
  current: await eda.dmt_SelectControl.getCurrentDocumentInfo(),
  project: await eda.dmt_Project.getCurrentProjectInfo()
};
