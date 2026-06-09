# Week 6 Reflection

## 1. What is the key difference between calling an LLM once and using an agent?

Calling an LLM once means the model gives one response based only on the prompt and the context it already has. It does not take action by itself.

Using an agent means the model can decide which tool to call, use the result of that tool, and then continue working until the task is completed. In this lab, the AI assistant was not only answering questions. It could call book-management tools such as `get_books`, `get_book_by_id`, `add_book`, `update_book_status`, and `delete_book`.

For example, when I tested the message, “I just finished reading Dune and want to give it 5 stars. Also, what am I currently reading?”, the agent first checked the book list, then updated Dune to `read` with a rating of 5, and then checked the currently reading books again. That is different from a single LLM response because the agent actually used tools to complete a multi-step task.

## 2. The agent receives tool results back as "user" role messages. Why does this work? What does it tell you about how LLMs handle context?

This works because the LLM needs the tool result to become part of the conversation context. The tool result is not the final answer by itself. It is new information that the model needs in order to decide what to do next.

When the result is added back as a `user` role message with a `tool_result`, the model can read that result during the next loop iteration. This tells me that LLMs do not directly remember tool results unless those results are placed back into the message history. The agent loop works by repeatedly giving the model updated context.

In this lab, after the agent called `get_books`, the returned book list became part of the conversation. Then the model used that information to decide whether it should call `update_book_status`, call another tool, or return a final response.

## 3. What would happen if your tool descriptions were vague or incorrect? Give a specific example of how bad descriptions could cause wrong behavior.

If the tool descriptions were vague or incorrect, the agent might choose the wrong tool or send the wrong input to a tool. The LLM relies on the tool names, descriptions, and input schemas to decide what each tool is for.

For example, if the `update_book_status` tool description did not clearly say that it updates a book's status and optional rating, the agent might try to use `add_book` instead of updating an existing book. If the `delete_book` tool description was unclear, the agent might delete a book when the user only wanted to ask about it.

A vague description could also cause problems with ambiguous requests. For example, if the user says, “Remove the book about George Orwell,” the agent should first look up the books and identify the correct one. If the descriptions are bad, the agent might call `delete_book` too early and remove the wrong book.

## 4. You now use Claude Code every day. Describe its behavior in terms of what you learned today: what tools does it likely have? How is the agent loop running?

Claude Code behaves like an agent because it can do more than generate text. It can inspect project files, search code, suggest changes, edit files, and help run terminal commands. Based on this lab, Claude Code likely has tools for reading files, writing files, listing directories, searching code, and interacting with the terminal.

The agent loop probably works like this: Claude Code receives my request, decides whether it needs to inspect files or run a command, calls the appropriate tool, reads the result, and then continues until it can answer or make the requested code change.

This is similar to the Week 6 lab because the model is not just producing one answer. It uses tools step by step, and each tool result becomes new context for the next step.

## 5. What could go wrong if an agent had the ability to DELETE books and there was no human-in-the-loop check?

If an agent can delete books without human confirmation, it could delete the wrong book because of a vague request, a misunderstanding, or an incorrect tool call.

For example, if the user says, “Remove the George Orwell book,” there might be more than one Orwell-related book in the database. If the agent deletes immediately without confirmation, it could remove the wrong record.

A safer design would require confirmation before destructive actions. The agent should say something like, “I found 1984 by George Orwell. Do you want me to delete this book?” Only after the user confirms should the agent call `delete_book`.

This is important because delete actions can cause data loss. Agents are useful because they can take action, but dangerous actions should still include human-in-the-loop approval.
