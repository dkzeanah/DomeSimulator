import { bindings, defineConfig, defineContainer, exports, triggers } from 'cf/config';
import * as entrypoint from './worker.ts' with { type: 'cf-worker' };
const studio = defineContainer({ name: 'zeanahlab-production-studio', schedulingPolicy: 'durable-object', ssh:{enabled:false}, images: { base: { dockerfile: '../website/private/cloud-studio-build-v4/Dockerfile' } } });
export default defineConfig({
  worker: {
    name: 'zeanahlab-production-studio', entrypoint, compatibilityDate: '2026-12-09', workersDev: false, previewUrls: false,
    observability: { enabled: true },
    triggers: [triggers.scheduled({schedule:'* * * * *'})],
    env: { STUDIO: bindings.durableObject({ worker: 'zeanahlab-production-studio', exportName: 'ProductionStudio' }),
      CLOUD_ENABLED: bindings.text('false'), MONTHLY_ACTIVE_MINUTES: bindings.text('0'), OWNER_ID: bindings.text(''),
      STUDIO_R2_ENDPOINT: bindings.text('https://ab55aac2f343a6342657aac1b34713f8.r2.cloudflarestorage.com'),
      STUDIO_R2_BUCKET: bindings.text('zeanahlab-studio-workspaces'), AWS_ACCESS_KEY_ID: bindings.secret(),
      AWS_SECRET_ACCESS_KEY: bindings.secret(), BOOK_BUILDER_TOKEN: bindings.secret(), PRODUCTION_STUDIO_KEY: bindings.secret() },
    exports: { ProductionStudio: exports.durableObject({ storage: 'sqlite', container: studio }) },
  }, containers: [studio],
});
