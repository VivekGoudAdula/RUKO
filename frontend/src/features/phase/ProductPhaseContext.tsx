import { createContext, useContext, useEffect, useState, type ReactElement, type ReactNode } from 'react';
import { PRODUCT_PHASE } from '@/config/appConfig';
import {
  getFeatureFlagsForPhase,
  mergeBackendFeatures,
  type FeatureFlags,
  type ProductPhase,
} from '@/config/features';
import { getCapabilities } from '@/services/systemService';

interface ProductPhaseContextValue {
  productPhase: ProductPhase;
  phase3Enabled: boolean;
  features: FeatureFlags;
}

const ProductPhaseContext = createContext<ProductPhaseContextValue>({
  productPhase: PRODUCT_PHASE,
  phase3Enabled: PRODUCT_PHASE >= 3,
  features: getFeatureFlagsForPhase(PRODUCT_PHASE),
});

/**
 * Synchronizes frontend feature flags with backend RUKO_PRODUCT_PHASE via /api/capabilities,
 * while safely defaulting to Phase 2 without an .env file.
 */
export function ProductPhaseProvider({ children }: { children: ReactNode }): ReactElement {
  const [features, setFeatures] = useState<FeatureFlags>(() =>
    getFeatureFlagsForPhase(PRODUCT_PHASE),
  );

  useEffect(() => {
    const controller = new AbortController();
    void (async () => {
      const result = await getCapabilities(controller.signal);
      if (controller.signal.aborted || !result.ok) return;
      if (typeof result.data.product_phase === 'number') {
        setFeatures(mergeBackendFeatures(result.data.product_phase, result.data.features));
      }
    })();
    return () => {
      controller.abort();
    };
  }, []);

  return (
    <ProductPhaseContext.Provider
      value={{
        productPhase: features.productPhase,
        phase3Enabled: features.phase3Enabled,
        features,
      }}
    >
      {children}
    </ProductPhaseContext.Provider>
  );
}

/**
 * Read active product phase and feature flags.
 * Safely falls back to default Phase 2 flags when rendered outside ProductPhaseProvider.
 */
// eslint-disable-next-line react-refresh/only-export-components
export function useProductFeatures(): ProductPhaseContextValue {
  return useContext(ProductPhaseContext);
}
