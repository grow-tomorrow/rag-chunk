using Microsoft.AspNetCore.Mvc;

namespace MyApp.Controllers
{
    [ApiController]
    [Route("api/[controller]")]
    public class UserController : ControllerBase
    {
        [HttpGet]
        public ActionResult<IEnumerable<User>> GetUsers()
        {
            return Ok(new List<User>());
        }

        [HttpPost]
        public ActionResult<User> CreateUser([FromBody] User user)
        {
            return CreatedAtAction(nameof(GetUsers), user);
        }
    }
}

