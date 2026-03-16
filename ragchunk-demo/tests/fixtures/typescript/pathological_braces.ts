/**
 * Pathological TypeScript fixture: braces in comments + template strings.
 * 
 * This fixture tests CST robustness with:
 * - Braces in comments: { } /* { } */
 * - Template strings with ${} expressions
 * - Nested object literals
 */

// Comment with braces: { key: "value" } /* nested { } */
const config = {
  api: {
    baseUrl: "https://api.example.com",
    // Another comment: { nested: true }
  }
};

function createRoute(path: string) {
  // Template string with expression: ${path}
  return `GET ${path}`;
}

// Function with template string containing braces
function generateCode(className: string) {
  return `
    class ${className} {
      constructor() {
        this.data = { key: "value" };
      }
    }
  `;
}

// Nested object with braces in comments
const routes = {
  users: {
    // Comment: { method: "GET" }
    list: "/users",
    get: (id: string) => `/users/${id}`, // Template: ${id}
  }
};
