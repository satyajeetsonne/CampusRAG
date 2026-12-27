export function getFriendlyError(error) {
  const code = error?.code
  const status = error?.status

  if (code === 'NETWORK_ERROR' || status === 0) {
    return {
      title: 'Connection problem',
      message: 'CampusRAG could not reach the server. Check your connection and try again.',
    }
  }

  if (code === 'HTTP_429' || status === 429) {
    return {
      title: 'Too many requests',
      message: 'Please wait a moment before asking another question.',
    }
  }

  if (code === 'HTTP_422' || status === 422) {
    return {
      title: 'Question not accepted',
      message: 'Please enter a shorter question and try again.',
    }
  }

  if (code === 'INVALID_RESPONSE') {
    return {
      title: 'Unexpected server response',
      message: 'CampusRAG received an unreadable response. Please try again.',
    }
  }

  if (
    code === 'NETWORK_ERROR' ||
    code === 'HTTP_503' ||
    code === 'HTTP_502' ||
    code === 'HTTP_500' ||
    status >= 500
  ) {
    return {
      title: 'CampusRAG is unavailable',
      message: 'The answer service is temporarily unavailable. Please try again shortly.',
    }
  }

  return {
    title: 'Something went wrong',
    message: 'We could not answer that question right now. Please try again.',
  }
}
