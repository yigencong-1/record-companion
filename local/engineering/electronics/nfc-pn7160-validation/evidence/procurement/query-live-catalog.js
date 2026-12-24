const document = await eda.dmt_SelectControl.getCurrentDocumentInfo();
const codes = ['C3303790','C3008209','C437367','C19666','C14663','C15849','C23630','C519488','C519562','C513699','C513648','C77026','C23162','C25804','C17952','C4190','C23212','C9900018349','C9900010030'];
const results = await Promise.allSettled(codes.map(code => eda.lib_Device.getByLcscIds(code, undefined, true)));
return { observed_at: new Date().toISOString(), read_only: true, document, queries: results.map((result,index) => ({ code:codes[index], ...result })) };
