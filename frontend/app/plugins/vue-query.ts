import { QueryClient, VueQueryPlugin, dehydrate, hydrate, type DehydratedState } from '@tanstack/vue-query'
import { isApiError } from '~/services/errors'

declare module '#app' {
  interface NuxtApp {
    $queryClient: QueryClient
  }
}

declare module 'vue' {
  interface ComponentCustomProperties {
    $queryClient: QueryClient
  }
}

type QueryPayload = { vueQuery?: DehydratedState }

// One QueryClient per SSR request / per SPA session; server-fetched caches travel in the Nuxt payload.
export default defineNuxtPlugin((nuxtApp) => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 60_000,
        gcTime: 5 * 60_000,
        refetchOnWindowFocus: false,
        // Retry transient failures only; 4xx ApiErrors are final answers.
        retry: (failureCount, error) => {
          if (isApiError(error) && error.status >= 400 && error.status < 500) return false
          return failureCount < 2
        },
      },
    },
  })

  nuxtApp.vueApp.use(VueQueryPlugin, { queryClient })
  nuxtApp.provide('queryClient', queryClient)

  const payload = nuxtApp.payload as QueryPayload
  if (import.meta.server) {
    nuxtApp.hooks.hook('app:rendered', () => {
      payload.vueQuery = dehydrate(queryClient)
    })
  } else if (payload.vueQuery) {
    hydrate(queryClient, payload.vueQuery)
  }
})
