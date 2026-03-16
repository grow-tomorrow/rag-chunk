using Microsoft.AspNetCore.Mvc;

namespace MyApp.Controllers
{
    [Route("api/[controller]")]
    public class UserController : Controller
    {
        [HttpGet]
        public IActionResult GetUsers()
        {
            return Ok(new { users = new[] { } });
        }

        [HttpGet("{id}")]
        public IActionResult GetUser(int id)
        {
            return Ok(new { user_id = id });
        }

        [HttpPost]
        public IActionResult CreateUser([FromBody] User user)
        {
            return CreatedAtAction(nameof(GetUser), new { id = user.Id }, user);
        }
    }
}

