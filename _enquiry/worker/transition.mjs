import { handleEnquiry } from './index.mjs';

export default {
    fetch(request, env) {
        return handleEnquiry(request, env, { requireFullName: false });
    },
};
