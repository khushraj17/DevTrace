
from app.schemas.evaluation import RetrievalTestCase


REQUESTS_REPOSITORY_ID = (
    "334f7ebd-3e29-462d-aaad-8d5ff67a82a6"
)


EVALUATION_DATASET = [
    RetrievalTestCase(
        question="Where is HTTPDigestAuth.handle_401 defined?",
        relevant_symbols=[
            "HTTPDigestAuth.handle_401",
        ],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    RetrievalTestCase(
        question="Where is the Digest Authorization header generated?",
        relevant_symbols=[
            "HTTPDigestAuth.build_digest_header",
        ],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    RetrievalTestCase(
        question="Where is HTTP Basic Authentication implemented?",
        relevant_symbols=[
            "HTTPBasicAuth",
            "HTTPBasicAuth.__call__",
        ],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    RetrievalTestCase(
        question="How does Digest Authentication handle a 401 response?",
        relevant_symbols=[
            "HTTPDigestAuth.handle_401",
            "HTTPDigestAuth.build_digest_header",
        ],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    RetrievalTestCase(
        question="Where is the Digest authentication retry counter reset during redirects?",
        relevant_symbols=[
            "HTTPDigestAuth.handle_redirect",
        ],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),
        # 6. Basic authentication call behavior
    RetrievalTestCase(
        question="Where is the Basic Authentication call behavior implemented?",
        relevant_symbols=["HTTPBasicAuth.__call__"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 7. Digest authentication call behavior
    RetrievalTestCase(
        question="Where is Digest Authentication applied to a request?",
        relevant_symbols=["HTTPDigestAuth.__call__"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 8. Authentication preparation
    RetrievalTestCase(
        question="Where does a prepared request apply its authentication configuration?",
        relevant_symbols=["PreparedRequest.prepare_auth"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 9. Redirect target detection
    RetrievalTestCase(
        question="Where does Requests identify the target URL of a redirect?",
        relevant_symbols=["SessionRedirectMixin.get_redirect_target"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 10. Redirect processing
    RetrievalTestCase(
        question="Where does Requests follow HTTP redirects?",
        relevant_symbols=["SessionRedirectMixin.resolve_redirects"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 11. Authentication rebuilding
    RetrievalTestCase(
        question="Where are authentication headers rebuilt when following redirects?",
        relevant_symbols=["SessionRedirectMixin.rebuild_auth"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 12. Authentication stripping
    RetrievalTestCase(
        question="Where does Requests decide whether authentication should be removed during a redirect?",
        relevant_symbols=["SessionRedirectMixin.should_strip_auth"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 13. Response redirect detection
    RetrievalTestCase(
        question="Where does a Response determine whether it represents a redirect?",
        relevant_symbols=["Response.is_redirect"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 14. Session request handling
    RetrievalTestCase(
        question="Where does the Session object handle a request?",
        relevant_symbols=["Session.request"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),

    # 15. Session sending
    RetrievalTestCase(
        question="Where does the Session send an HTTP request?",
        relevant_symbols=["Session.send"],
        repository_id=REQUESTS_REPOSITORY_ID,
    ),
]
