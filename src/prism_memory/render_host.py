"""Render free-tier entry point. Synthetic, disposable data only."""
from __future__ import annotations
import json
import os
from fastapi.responses import RedirectResponse
from prism_memory.api.app import create_app
from prism_memory.demo import DEMO_USER, replay
from prism_memory.storage.store import Store


def create_render_app():
    token = os.environ.get('PRISM_DEMO_TOKEN', '')
    if len(token) < 32 or not token.isascii() or not token.isprintable() or token.strip() != token:
        raise RuntimeError('Set PRISM_DEMO_TOKEN to a high-entropy ASCII secret (32+ characters).')
    # Isolated demo principal; never import actual persona data or accept other user IDs.
    os.environ['PRISM_CLIENT_TOKENS'] = json.dumps({token: {
        'user_id': DEMO_USER, 'role': 'owner', 'scopes': ['general', 'private'],
        'sensitivities': ['general', 'private', 'sensitive'],
    }})
    # The hosted build is deliberately offline. No outbound model calls.
    os.environ.pop('LLM_MODEL', None)
    os.environ['API_SPEND_LIMIT_USD'] = '0'
    store = Store(':memory:')
    try:
        # Rebuild the canonical demonstration on every new instance. Seed using the real API.
        story = replay(store, create_app(store), token)
        app = create_app(store)
    except BaseException:
        store.close()
        raise
    app.state.demo_story = story
    app.state.hosted_demo = True

    @app.get('/', include_in_schema=False)
    def root():
        return RedirectResponse('/demo')

    @app.middleware('http')
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    return app


def main():
    import uvicorn
    uvicorn.run(create_render_app(), host='0.0.0.0',
                port=int(os.environ.get('PORT', '10000')), workers=1,
                limit_concurrency=32, timeout_keep_alive=5)


if __name__ == '__main__':
    main()
