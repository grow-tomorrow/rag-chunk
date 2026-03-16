<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use App\Models\User;

class UserController extends Controller
{
    public function index()
    {
        return response()->json(['users' => []]);
    }

    public function show($id)
    {
        return response()->json(['user_id' => $id]);
    }
}

// Laravel model
class User extends Model
{
    protected $table = 'users';
    
    protected $fillable = ['username', 'email'];
}

// Laravel route (in routes file)
Route::get('/api/users', [UserController::class, 'index']);
Route::post('/api/users', [UserController::class, 'store']);

