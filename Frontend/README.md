# CampusRAG frontend

The frontend is a React application built with Vite, React Router, and Tailwind
CSS. Its chat and document pages are intentionally placeholders while the
application shell and API client are established.

## Development

```sh
npm install
npm run dev
```

Set `VITE_API_BASE_URL` to the backend API base URL, for example
`http://localhost:8000/api`. Values prefixed with `VITE_` are included in the
browser bundle, so use this variable only for public configuration such as the
API URL. Admin keys are entered in the application and kept in browser
`sessionStorage`.

## Checks

```sh
npm run lint
npm run build
```
