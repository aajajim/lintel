// The development server sends /api to the back end, as the web server does in
// each environment. `tools/run.py` says where it is.
const target = process.env.API_ADDRESS ?? 'http://127.0.0.1:8000';

export default { '/api': { target, pathRewrite: { '^/api': '' } } };
