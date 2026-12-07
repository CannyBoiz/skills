from sources_api.problems import ProblemError


class SourceUrlConflictError(ProblemError):
    code = "source_url_conflict"
    status = 409
    detail = "A Source with this URL already exists."
