# Week 4 API Reflection

In this assignment, I built a Book Tracker full-stack application using FastAPI, PostgreSQL, Docker Compose, and a Next.js frontend.

The backend provides CRUD API routes for books, including creating, reading, updating, and deleting book records. I tested the backend using the FastAPI Swagger documentation at `/docs`.

One issue I fixed was the Docker Compose configuration. The first version only included the PostgreSQL database service. I updated it to include both the `db` service and the `backend` service so the API can run together with the database.

I also added CORS middleware to the FastAPI backend. This was necessary because the frontend runs on `localhost:3000` and the backend runs on `localhost:8000`. Without CORS, the browser would block frontend API requests.

For the frontend, I created a Next.js page that connects to the backend using the `NEXT_PUBLIC_API_URL` environment variable. The frontend can display the book list, add a new book, view book details, update a book, and delete a book.

I also added loading and error states so the user can see when the frontend is loading data or when an API request fails.

This project helped me understand how frontend, backend, database, Docker Compose, environment variables, and API testing work together in a full-stack application.